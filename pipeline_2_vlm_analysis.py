"""
Pipeline 2 — DEM → 2-D elevation arrays → local VLM (Gemma 3 via Ollama).

Maps to the original spec for the AI/VLM-vector module:
    * 切り出し (Cropping)         32×32 / 64×64 px around each sink centre
    * 正規化 (Normalization)      minmax | relative_center | zscore
    * 形式変換                    CSV-style 2-D string + flattened 1-D vector
                                  packaged as JSON
    * メタデータ                  max_depth, area, mean_slope, …
    * 配列を AI プロンプトに埋めて推論する  ← this pipeline does that step

The VLM runs in a Docker container (``docker/docker-compose.yml``) with a
pinned Ollama image and a pinned Gemma 3 model tag. ``--mock`` lets you run
the whole pipeline shape without contacting a server (useful when no GPU /
no model has been pulled yet).

Buildings are intentionally NOT used here — that's pipeline 1's job.
Pipeline 3 stitches the two together.

CLI surface is identical to pipeline 1's range flags.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from sink_detection import detect_sinks
from terrain_vectorizer import (
    NormalizationMode, build_prompt_block, save_patches_json, vectorize_sinks,
)
from manifest import write_manifest
from pipeline_common import add_input_flags, acquire_dem, resolve_bbox
import vlm_client


def run(
    dem_path: str | None,
    out_dir: str,
    *,
    bbox_wgs84: tuple[float, float, float, float] | None = None,
    dem_zoom: int = 14,
    min_depth: float = 0.10,
    min_area_m2: float = 50.0,
    max_depth: float | None = None,
    max_area_m2: float | None = None,
    backend: str = "auto",
    min_slope_deg: float = 0.1,
    top: int | None = 10,
    patch_size: int = 32,
    normalization: NormalizationMode = "relative_center",
    decimals: int = 3,
    vlm_host: str = vlm_client.DEFAULT_HOST,
    vlm_model: str = vlm_client.DEFAULT_MODEL,
    vlm_temperature: float = 0.0,
    vlm_seed: int = 42,
    mock: bool = False,
) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    produced: list[Path] = []

    # ---- 0) Acquire DEM ----
    dem_path, fetched_bbox, fetched_files = acquire_dem(
        dem_path, bbox_wgs84, out, dem_zoom=dem_zoom,
    )
    produced += fetched_files

    # ---- 1) FillSink (same algorithm as pipeline 1) ----
    print(f"[1/4] FillSink on {dem_path} (backend={backend})")
    sinks_gdf, rasters, sink_info = detect_sinks(
        dem_path,
        min_depth=min_depth, min_area_m2=min_area_m2,
        max_depth=max_depth, max_area_m2=max_area_m2,
        backend=backend, min_slope_deg=min_slope_deg,
        depth_out=out / "depth.tif",
        sinks_out=out / "sinks.geojson",
    )
    produced += [out / "depth.tif", out / "sinks.geojson"]
    print(f"      backend_used={sink_info['backend_used']}  → {len(sinks_gdf)} sink(s)")

    # ---- 2) Top-N ranking by depth × log(area) (no buildings here) ----
    sinks_gdf = sinks_gdf.copy()
    sinks_gdf["score"] = sinks_gdf["max_depth"] * \
        (sinks_gdf["area_m2"].clip(lower=1.0)).apply(lambda a: __import__("math").log1p(a))
    sinks_gdf = sinks_gdf.sort_values("score", ascending=False).reset_index(drop=True)
    if top is not None:
        sinks_gdf = sinks_gdf.head(top).reset_index(drop=True)
    print(f"      kept top {len(sinks_gdf)} sink(s) for VLM analysis")

    # ---- 3) Vectorize each sink into a 2-D / 1-D array + metadata ----
    print(f"[2/4] Vectorizing patches ({patch_size}×{patch_size}, norm={normalization})")
    patches = vectorize_sinks(
        sinks_gdf, rasters,
        patch_size=patch_size, normalization=normalization, decimals=decimals,
    )
    save_patches_json(patches, out / "vlm_patches.json")
    (out / "vlm_prompt.txt").write_text(
        "\n\n".join(build_prompt_block(p) for p in patches)
    )
    produced += [out / "vlm_patches.json", out / "vlm_prompt.txt"]
    print(f"      → {len(patches)} patch(es)")

    # ---- 4) Send patches to the local VLM ----
    if not mock and not vlm_client.server_available(vlm_host):
        print(f"[3/4] Ollama at {vlm_host} unreachable — switching to --mock.")
        print("      (start it with: cd docker && docker compose up -d)")
        mock = True

    print(f"[3/4] VLM analysis (model={vlm_model}, mock={mock})")
    prompt_blocks = [(p.sink_id, build_prompt_block(p)) for p in patches]
    responses = vlm_client.analyze_patches(
        prompt_blocks,
        model=vlm_model, host=vlm_host,
        temperature=vlm_temperature, seed=vlm_seed,
        mock=mock, progress=True,
    )

    vlm_out = out / "vlm_responses.json"
    vlm_out.write_text(json.dumps(
        [asdict(r) for r in responses], ensure_ascii=False, indent=2,
    ))
    produced.append(vlm_out)
    print(f"      → {vlm_out}")

    # ---- Manifest ----
    print("[4/4] Writing manifest")
    inputs: dict = {"dem": dem_path}
    if fetched_bbox is not None:
        inputs["dem_source"] = {"type": "gsi", "zoom": dem_zoom,
                                 "bbox_wgs84": list(fetched_bbox)}

    manifest_path = write_manifest(
        out,
        inputs=inputs,
        parameters={
            "pipeline": "2_vlm_analysis",
            "backend_used": sink_info["backend_used"],
            "min_slope_deg": min_slope_deg,
            "min_depth": min_depth, "min_area_m2": min_area_m2,
            "max_depth": max_depth, "max_area_m2": max_area_m2,
            "top": top,
            "patch_size": patch_size,
            "normalization": normalization,
            "decimals": decimals,
            "vlm": {
                "temperature": vlm_temperature, "seed": vlm_seed,
                **vlm_client.vlm_run_meta(model=vlm_model, host=vlm_host, mock=mock),
            },
        },
        output_files=produced,
        extra={"summary": {
            "n_sinks_total": int(sink_info["n_sinks"]),
            "n_patches_sent": int(len(patches)),
            "cell_size_m": sink_info["cell_size_m"],
            "crs": sink_info["crs"],
        }},
    )
    print(f"      Manifest: {manifest_path}")
    print("Done.")
    return json.loads(Path(manifest_path).read_text())


def main() -> None:
    p = argparse.ArgumentParser(
        description="Pipeline 2 — DEM → 2-D arrays → local VLM (Gemma) via Ollama.",
    )
    add_input_flags(p)
    p.add_argument("--backend", choices=("auto", "richdem", "saga", "pure"), default="auto")
    p.add_argument("--min-slope", type=float, default=0.1)
    p.add_argument("--min-depth", type=float, default=0.10)
    p.add_argument("--min-area", type=float, default=50.0)
    p.add_argument("--max-depth", type=float, default=None)
    p.add_argument("--max-area", type=float, default=None)
    p.add_argument("--top", type=int, default=10,
                   help="How many top sinks to send to the VLM (default: 10).")
    p.add_argument("--patch-size", type=int, default=32, choices=(32, 64))
    p.add_argument("--normalization", default="relative_center",
                   choices=("minmax", "relative_center", "zscore"))
    p.add_argument("--decimals", type=int, default=3)
    p.add_argument("--vlm-host", default=vlm_client.DEFAULT_HOST)
    p.add_argument("--vlm-model", default=vlm_client.DEFAULT_MODEL,
                   help=f"Ollama model tag (default: {vlm_client.DEFAULT_MODEL}).")
    p.add_argument("--vlm-temperature", type=float, default=0.0)
    p.add_argument("--vlm-seed", type=int, default=42)
    p.add_argument("--mock", action="store_true",
                   help="Skip the actual VLM call; emit placeholder responses.")
    args = p.parse_args()

    run(
        args.dem, args.out_dir,
        bbox_wgs84=resolve_bbox(args), dem_zoom=args.dem_zoom,
        min_depth=args.min_depth, min_area_m2=args.min_area,
        max_depth=args.max_depth, max_area_m2=args.max_area,
        backend=args.backend, min_slope_deg=args.min_slope,
        top=args.top,
        patch_size=args.patch_size, normalization=args.normalization,
        decimals=args.decimals,
        vlm_host=args.vlm_host, vlm_model=args.vlm_model,
        vlm_temperature=args.vlm_temperature, vlm_seed=args.vlm_seed,
        mock=args.mock,
    )


if __name__ == "__main__":
    main()
