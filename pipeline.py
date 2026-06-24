"""
End-to-end pipeline: DEM → FillSink (Wang & Liu) → buildings → ranked at-risk
list → CSV / PNG / VLM patches / reproducibility manifest.

Design goals
------------
    * Free      — no commercial deps; SAGA optional, RichDEM optional.
    * Fast      — auto-picks the fastest QGIS-faithful backend available.
    * Reproducible — every run writes manifest.json with input hashes,
      parameters, library versions, and output hashes.
    * Automatic — given just a DEM, finds and ranks all sinks; given a CRS
      and OSM access, locates affected buildings without manual setup.

Examples
--------
    python pipeline.py dem_utm.tif --out-dir results/
    python pipeline.py dem_utm.tif --out-dir results/ --source gsi --gsi-path bld.gml
    python pipeline.py dem_utm.tif --out-dir results/ --vlm-patches --top 20
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import rasterio

from sink_detection import detect_sinks
from building_loader import load_buildings_for_dem
from flood_analysis import (
    find_at_risk_buildings, rank_sinks_by_risk, export_csv, render_map,
)
from terrain_vectorizer import vectorize_sinks, save_patches_json, build_prompt_block
from manifest import write_manifest
from dem_fetcher import fetch_dem_for_bbox
from geocoder import geocode, shrink_bbox


def run(
    dem_path: str | None,
    out_dir: str,
    *,
    bbox_wgs84: tuple[float, float, float, float] | None = None,
    dem_zoom: int = 14,
    dem_source: str = "gsi",
    source: str = "osm",
    gsi_path: str | None = None,
    min_depth: float = 0.10,
    min_area_m2: float = 50.0,
    max_depth: float | None = None,
    max_area_m2: float | None = None,
    backend: str = "auto",
    min_slope_deg: float = 0.1,
    top: int | None = None,
    basemap: bool = False,
    vlm_patches: bool = False,
    patch_size: int = 32,
    skip_buildings: bool = False,
) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    produced: list[Path] = []

    # ---- 0) DEM auto-fetch (when --bbox given instead of a local file) ----
    fetched_bbox = None
    if dem_path is None:
        if bbox_wgs84 is None:
            raise ValueError("Either dem_path or bbox_wgs84 must be provided.")
        print(f"[0/5] Fetching DEM (source={dem_source}, zoom={dem_zoom})")
        dem_path = str(fetch_dem_for_bbox(
            bbox_wgs84, out, zoom=dem_zoom, source=dem_source, reproject=True,
        ))
        produced += [Path(out) / "dem_mercator.tif", Path(dem_path)]
        fetched_bbox = bbox_wgs84

    # ---- 1) FillSink (Wang & Liu) ----
    print(f"[1/5] FillSink on {dem_path} (backend={backend}, min_slope={min_slope_deg}°)")
    sinks_gdf, rasters, sink_info = detect_sinks(
        dem_path,
        min_depth=min_depth,
        min_area_m2=min_area_m2,
        max_depth=max_depth,
        max_area_m2=max_area_m2,
        backend=backend,
        min_slope_deg=min_slope_deg,
        depth_out=out / "depth.tif",
        sinks_out=out / "sinks.geojson",
    )
    produced += [out / "depth.tif", out / "sinks.geojson"]
    print(f"      backend_used={sink_info['backend_used']}  → {len(sinks_gdf)} sink(s)")

    # ---- 2) Buildings ----
    if skip_buildings:
        print("[2/5] Buildings: skipped (--skip-buildings)")
        buildings = sinks_gdf.iloc[0:0][["geometry"]].copy()
        buildings["building_id"] = []
        buildings["source"] = []
    else:
        print(f"[2/5] Loading buildings (source={source})")
        with rasterio.open(dem_path) as src:
            dem_bounds = src.bounds
            dem_crs = src.crs
        buildings = load_buildings_for_dem(
            dem_bounds, dem_crs, source=source, gsi_path=gsi_path,
        )
        print(f"      → {len(buildings)} building footprint(s)")

    # ---- 3) Overlay ----
    print("[3/5] Spatial overlay")
    at_risk = find_at_risk_buildings(sinks_gdf, buildings, rasters)
    print(f"      → {len(at_risk)} at-risk building(s)")

    # ---- 4) Risk ranking ----
    print("[4/5] Ranking sinks by composite risk score")
    ranked = rank_sinks_by_risk(sinks_gdf, at_risk)
    if top is not None:
        ranked = ranked.head(top).copy()
        keep_ids = set(ranked["sink_id"].tolist())
        sinks_gdf = sinks_gdf[sinks_gdf["sink_id"].isin(keep_ids)].reset_index(drop=True)
        at_risk = at_risk[at_risk["sink_id"].isin(keep_ids)].reset_index(drop=True)
    ranked_path = out / "sinks_ranked.csv"
    ranked.drop(columns="geometry").to_csv(ranked_path, index=False)
    produced.append(ranked_path)

    # ---- 5) Outputs ----
    print("[5/5] Writing outputs")
    csv_path = out / "at_risk_buildings.csv"
    png_path = out / "flood_risk_map.png"
    export_csv(at_risk, csv_path)
    render_map(sinks_gdf, buildings, at_risk, png_path, basemap=basemap)
    produced += [csv_path, png_path]
    print(f"      CSV (at-risk):  {csv_path}")
    print(f"      CSV (ranked):   {ranked_path}")
    print(f"      PNG:            {png_path}")

    if vlm_patches and len(sinks_gdf):
        patches = vectorize_sinks(sinks_gdf, rasters, patch_size=patch_size)
        save_patches_json(patches, out / "vlm_patches.json")
        (out / "vlm_prompt.txt").write_text(
            "\n\n".join(build_prompt_block(p) for p in patches)
        )
        produced += [out / "vlm_patches.json", out / "vlm_prompt.txt"]
        print(f"      VLM JSON:   {out / 'vlm_patches.json'}")
        print(f"      VLM prompt: {out / 'vlm_prompt.txt'}")

    # ---- Manifest ----
    inputs: dict = {"dem": dem_path}
    if fetched_bbox is not None:
        inputs["dem_source"] = {
            "type": dem_source, "zoom": dem_zoom, "bbox_wgs84": list(fetched_bbox),
        }
    if source == "gsi" and gsi_path:
        inputs["gsi_buildings"] = gsi_path
    elif not skip_buildings and source == "osm":
        inputs["osm_buildings"] = "OpenStreetMap (Overpass) — fetched at run time"

    manifest_path = write_manifest(
        out,
        inputs=inputs,
        parameters={
            "backend_requested": backend,
            "backend_used": sink_info["backend_used"],
            "min_slope_deg": min_slope_deg,
            "min_depth": min_depth,
            "min_area_m2": min_area_m2,
            "top": top,
            "patch_size": patch_size if vlm_patches else None,
            "building_source": None if skip_buildings else source,
        },
        output_files=produced,
        extra={
            "summary": {
                "n_sinks_total": int(sink_info["n_sinks"]),
                "n_sinks_kept": int(len(sinks_gdf)),
                "n_buildings": int(len(buildings)),
                "n_at_risk": int(len(at_risk)),
                "cell_size_m": sink_info["cell_size_m"],
                "crs": sink_info["crs"],
            }
        },
    )
    print(f"      Manifest:   {manifest_path}")

    print("Done.")
    return json.loads(Path(manifest_path).read_text())


def main() -> None:
    p = argparse.ArgumentParser(description="Flood-risk building pipeline (Wang & Liu).")
    p.add_argument("dem", nargs="?", default=None,
                   help="Input DEM GeoTIFF (projected CRS, metres). "
                        "Omit and use --bbox to auto-fetch from GSI.")
    p.add_argument("--bbox",
                   help='WGS84 bbox "lon_min,lat_min,lon_max,lat_max" '
                        "to auto-fetch the DEM (overrides positional dem if given).")
    p.add_argument("--place",
                   help='Place name (e.g., "箱根町", "Hakone, Japan") — geocoded '
                        "to a bbox via Nominatim. Combined with --max-side to crop.")
    p.add_argument("--max-side", type=float, default=0.10,
                   help="Cap bbox side in degrees when using --place "
                        "(default 0.10° ≈ 11 km, keeps RAM/network bounded).")
    p.add_argument("--country", default=None,
                   help="ISO country code to constrain --place lookup (e.g., jp).")
    p.add_argument("--dem-source", default="gsi", choices=("gsi",),
                   help="DEM source for --bbox (default: gsi).")
    p.add_argument("--dem-zoom", type=int, default=14,
                   help="GSI tile zoom level (default 14 = ~10 m).")
    p.add_argument("--out-dir", default="results", help="Output directory.")
    p.add_argument("--source", choices=("osm", "gsi"), default="osm")
    p.add_argument("--gsi-path", help="Path to GSI GML/Shapefile (when --source gsi).")
    p.add_argument("--backend", choices=("auto", "richdem", "saga", "pure"), default="auto",
                   help="FillSink backend (default: auto — saga > richdem > pure).")
    p.add_argument("--min-slope", type=float, default=0.1,
                   help="Wang & Liu min-slope in degrees (default: 0.1, SAGA/QGIS default).")
    p.add_argument("--min-depth", type=float, default=0.10)
    p.add_argument("--min-area", type=float, default=50.0)
    p.add_argument("--max-depth", type=float, default=None,
                   help="Drop sinks deeper than this (m) — excludes calderas etc.")
    p.add_argument("--max-area", type=float, default=None,
                   help="Drop sinks larger than this area (m^2).")
    p.add_argument("--top", type=int, default=None,
                   help="Keep only the top-N sinks by risk score.")
    p.add_argument("--basemap", action="store_true")
    p.add_argument("--vlm-patches", action="store_true")
    p.add_argument("--patch-size", type=int, default=32, choices=(32, 64))
    p.add_argument("--skip-buildings", action="store_true",
                   help="Skip building lookup (sinks-only run).")
    args = p.parse_args()

    bbox = None
    if args.bbox:
        parts = [float(v) for v in args.bbox.split(",")]
        if len(parts) != 4:
            raise SystemExit("--bbox needs 4 comma-separated values")
        bbox = tuple(parts)
    elif args.place:
        hit = geocode(args.place, country=args.country)
        bbox = shrink_bbox(hit["bbox_wgs84"], args.max_side)
        print(f'[geocode] {args.place!r} → {hit["display_name"]}')
        print(f'           bbox (cropped to ≤{args.max_side}°) = '
              f'{bbox[0]:.4f},{bbox[1]:.4f},{bbox[2]:.4f},{bbox[3]:.4f}')
    if args.dem is None and bbox is None:
        raise SystemExit("Either positional DEM path, --bbox, or --place is required.")

    run(
        args.dem,
        args.out_dir,
        bbox_wgs84=bbox,
        dem_source=args.dem_source,
        dem_zoom=args.dem_zoom,
        source=args.source,
        gsi_path=args.gsi_path,
        min_depth=args.min_depth,
        min_area_m2=args.min_area,
        max_depth=args.max_depth,
        max_area_m2=args.max_area,
        backend=args.backend,
        min_slope_deg=args.min_slope,
        top=args.top,
        basemap=args.basemap,
        vlm_patches=args.vlm_patches,
        patch_size=args.patch_size,
        skip_buildings=args.skip_buildings,
    )


if __name__ == "__main__":
    main()
