"""
Terrain → AI/VLM-friendly vectorizer.

Given a DEM and a set of sink polygons (from ``sink_detection.detect_sinks``),
this module extracts a fixed-size elevation patch around each sink centre,
normalizes it for textual prompting, and serializes it as JSON containing:

    * the patch as a CSV-style 2-D string grid (human/LLM-readable),
    * the patch as a flattened 1-D vector,
    * per-sink statistics (max depth, area, mean slope, …),
    * provenance metadata (CRS, transform, patch size, normalization mode).

The output is intentionally compact and self-describing so it can be inlined
into a text prompt for a vision-language or text-only model.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Literal, Optional

import numpy as np
import rasterio
from rasterio.transform import Affine, rowcol
import geopandas as gpd

from sink_detection import DEMRasters


NormalizationMode = Literal["minmax", "relative_center", "zscore"]


# --------------------------------------------------------------------------- #
# Data classes
# --------------------------------------------------------------------------- #

@dataclass
class TerrainPatch:
    sink_id: int
    center_xy: tuple[float, float]      # in DEM CRS (metres)
    center_rowcol: tuple[int, int]
    patch_size: int                     # 32 or 64
    normalization: NormalizationMode
    elevation_raw: list[list[float]]    # original metres, for reference
    elevation_norm: list[list[float]]   # normalized 0..1 (or relative)
    grid_csv: str                       # human-readable CSV-style string
    flat_vector: list[float]            # row-major flatten of elevation_norm
    stats: dict                         # max_depth, area_m2, mean_slope_deg, …

    def to_json(self, **kwargs) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, **kwargs)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _crop_window(
    array: np.ndarray, row: int, col: int, size: int
) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """
    Crop a (size x size) window centred at (row, col), padding with edge values
    when the window falls outside the array.
    """
    half = size // 2
    r0, r1 = row - half, row - half + size
    c0, c1 = col - half, col - half + size

    pad_top = max(0, -r0)
    pad_left = max(0, -c0)
    pad_bottom = max(0, r1 - array.shape[0])
    pad_right = max(0, c1 - array.shape[1])

    r0c, r1c = max(0, r0), min(array.shape[0], r1)
    c0c, c1c = max(0, c0), min(array.shape[1], c1)
    cropped = array[r0c:r1c, c0c:c1c]

    if any((pad_top, pad_bottom, pad_left, pad_right)):
        cropped = np.pad(
            cropped,
            ((pad_top, pad_bottom), (pad_left, pad_right)),
            mode="edge",
        )
    return cropped, (r0, r1, c0, c1)


def _normalize(patch: np.ndarray, mode: NormalizationMode) -> np.ndarray:
    p = patch.astype("float64")
    if mode == "minmax":
        lo, hi = float(p.min()), float(p.max())
        if hi - lo < 1e-9:
            return np.zeros_like(p)
        return (p - lo) / (hi - lo)
    if mode == "relative_center":
        cy, cx = p.shape[0] // 2, p.shape[1] // 2
        return p - p[cy, cx]
    if mode == "zscore":
        mu, sigma = float(p.mean()), float(p.std())
        if sigma < 1e-9:
            return np.zeros_like(p)
        return (p - mu) / sigma
    raise ValueError(f"Unknown normalization mode: {mode}")


def _grid_to_csv_string(arr: np.ndarray, decimals: int = 3) -> str:
    """Render a 2-D array as a CSV-style string the LLM can read row-by-row."""
    fmt = f"{{:.{decimals}f}}"
    return "\n".join(",".join(fmt.format(v) for v in row) for row in arr)


def _mean_slope_deg(elevation_patch: np.ndarray, pixel_size: float) -> float:
    """
    Mean slope in degrees over the patch, computed from the gradient magnitude.
    ``pixel_size`` must be in the same horizontal units as elevation (metres).
    """
    if pixel_size <= 0:
        return float("nan")
    gy, gx = np.gradient(elevation_patch.astype("float64"), pixel_size)
    slope_rad = np.arctan(np.hypot(gx, gy))
    return float(np.degrees(slope_rad).mean())


# --------------------------------------------------------------------------- #
# Main API
# --------------------------------------------------------------------------- #

def vectorize_sink(
    sink_row: gpd.GeoSeries,
    rasters: DEMRasters,
    *,
    patch_size: int = 32,
    normalization: NormalizationMode = "relative_center",
    decimals: int = 3,
) -> TerrainPatch:
    """Vectorize a single sink (one row of the sinks GeoDataFrame)."""
    if patch_size not in (32, 64):
        raise ValueError("patch_size must be 32 or 64 to match the spec.")

    centroid = sink_row.geometry.centroid
    cx, cy = float(centroid.x), float(centroid.y)
    row, col = rowcol(rasters.transform, cx, cy)

    elev_patch, _ = _crop_window(rasters.elevation, int(row), int(col), patch_size)
    elev_norm = _normalize(elev_patch, normalization)

    # Pixel size in metres (assumes projected CRS — enforced upstream).
    px = abs(rasters.transform.a)
    py = abs(rasters.transform.e)
    pixel_size = math.sqrt(px * py)

    stats = {
        "max_depth_m": float(sink_row.get("max_depth", float("nan"))),
        "mean_depth_m": float(sink_row.get("mean_depth", float("nan"))),
        "area_m2": float(sink_row.get("area_m2", float("nan"))),
        "mean_slope_deg": _mean_slope_deg(elev_patch, pixel_size),
        "elev_min_m": float(elev_patch.min()),
        "elev_max_m": float(elev_patch.max()),
        "elev_center_m": float(elev_patch[patch_size // 2, patch_size // 2]),
        "pixel_size_m": pixel_size,
    }

    return TerrainPatch(
        sink_id=int(sink_row["sink_id"]),
        center_xy=(cx, cy),
        center_rowcol=(int(row), int(col)),
        patch_size=patch_size,
        normalization=normalization,
        elevation_raw=np.round(elev_patch, decimals).tolist(),
        elevation_norm=np.round(elev_norm, decimals).tolist(),
        grid_csv=_grid_to_csv_string(np.round(elev_norm, decimals), decimals=decimals),
        flat_vector=np.round(elev_norm.flatten(), decimals).tolist(),
        stats=stats,
    )


def vectorize_sinks(
    sinks: gpd.GeoDataFrame,
    rasters: DEMRasters,
    *,
    patch_size: int = 32,
    normalization: NormalizationMode = "relative_center",
    decimals: int = 3,
) -> list[TerrainPatch]:
    """Vectorize every sink in a GeoDataFrame."""
    return [
        vectorize_sink(
            sinks.iloc[i],
            rasters,
            patch_size=patch_size,
            normalization=normalization,
            decimals=decimals,
        )
        for i in range(len(sinks))
    ]


def save_patches_json(patches: Iterable[TerrainPatch], out_path: str | Path) -> None:
    """Write a list of patches as a single JSON document."""
    payload = {
        "version": 1,
        "count": 0,
        "patches": [],
    }
    items = list(patches)
    payload["count"] = len(items)
    payload["patches"] = [asdict(p) for p in items]
    Path(out_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2))


def build_prompt_block(patch: TerrainPatch) -> str:
    """
    Render a single patch as a self-contained text block suitable for inlining
    into a prompt. Includes a header, stats, and the CSV grid.
    """
    s = patch.stats
    header = (
        f"# Sink {patch.sink_id} | center=({patch.center_xy[0]:.1f}, {patch.center_xy[1]:.1f}) "
        f"| patch={patch.patch_size}x{patch.patch_size} | norm={patch.normalization}"
    )
    statline = (
        f"max_depth={s['max_depth_m']:.2f} m, area={s['area_m2']:.1f} m^2, "
        f"mean_slope={s['mean_slope_deg']:.2f} deg, "
        f"elev[min/center/max]={s['elev_min_m']:.1f}/{s['elev_center_m']:.1f}/{s['elev_max_m']:.1f} m"
    )
    return f"{header}\n{statline}\nGRID(CSV):\n{patch.grid_csv}"


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import argparse
    from sink_detection import detect_sinks

    p = argparse.ArgumentParser(
        description="Vectorize sinks from a DEM into AI/VLM-friendly JSON patches."
    )
    p.add_argument("dem", help="Input GeoTIFF DEM (projected CRS).")
    p.add_argument("--patch-size", type=int, default=32, choices=(32, 64))
    p.add_argument("--normalization", default="relative_center",
                   choices=("minmax", "relative_center", "zscore"))
    p.add_argument("--min-depth", type=float, default=0.10)
    p.add_argument("--min-area", type=float, default=50.0)
    p.add_argument("--decimals", type=int, default=3)
    p.add_argument("--out", required=True, help="Output JSON path.")
    p.add_argument("--prompt-out", help="Optional .txt with prompt-ready blocks.")
    args = p.parse_args()

    sinks, rasters = detect_sinks(
        args.dem, min_depth=args.min_depth, min_area_m2=args.min_area
    )
    patches = vectorize_sinks(
        sinks, rasters,
        patch_size=args.patch_size,
        normalization=args.normalization,
        decimals=args.decimals,
    )
    save_patches_json(patches, args.out)
    print(f"Wrote {len(patches)} patch(es) to {args.out}")

    if args.prompt_out:
        Path(args.prompt_out).write_text("\n\n".join(build_prompt_block(p) for p in patches))
        print(f"Wrote prompt blocks to {args.prompt_out}")
