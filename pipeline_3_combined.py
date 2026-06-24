"""
Pipeline 3 — Pipelines 1 + 2 combined.

What it does
------------
Runs the FillSink + housing logic of pipeline 1, then runs the
DEM-vectorize + local-VLM logic of pipeline 2 against the SAME sinks the
buildings were matched to. The final output joins each at-risk building to
the VLM's analysis of its containing sink.

The VLM only sees the elevation arrays; it does not see the building
attributes. That keeps the role of each component honest:
    * FillSink decides which sinks exist (algorithmic).
    * sjoin decides which buildings sit inside them (geometric).
    * VLM decides whether each sink looks "real" and what cause/risk it
      has (semantic, but evaluated only on the array).
The combined CSV is the only place all three signals meet.

CLI surface
-----------
Same range flags as pipelines 1 and 2 (file | --bbox | --place).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import rasterio

from sink_detection import detect_sinks
from building_loader import load_buildings_for_dem
from flood_analysis import (
    find_at_risk_buildings, rank_sinks_by_risk, export_csv, render_map,
)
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
    source: str = "osm",
    gsi_path: str | None = None,
    min_depth: float = 0.10,
    min_area_m2: float = 50.0,
    max_depth: float | None = None,
    max_area_m2: float | None = None,
    backend: str = "auto",
    min_slope_deg: float = 0.1,
    top: int | None = 10,
    basemap: bool = False,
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

    # ---- 0) DEM ----
    dem_path, fetched_bbox, fetched_files = acquire_dem(
        dem_path, bbox_wgs84, out, dem_zoom=dem_zoom,
    )
    produced += fetched_files

    # ---- 1) FillSink (Wang & Liu) ----
    print(f"[1/6] FillSink on {dem_path} (backend={backend})")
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

    # ---- 2) Buildings ----
    print(f"[2/6] Buildings (source={source})")
    with rasterio.open(dem_path) as src:
        dem_bounds = src.bounds
        dem_crs = src.crs
    buildings = load_buildings_for_dem(
        dem_bounds, dem_crs, source=source, gsi_path=gsi_path,
    )
    print(f"      → {len(buildings)} footprint(s)")

    # ---- 3) Overlay + ranking + top-N ----
    print("[3/6] Spatial overlay + risk ranking")
    at_risk = find_at_risk_buildings(sinks_gdf, buildings, rasters)
    ranked = rank_sinks_by_risk(sinks_gdf, at_risk)
    if top is not None:
        ranked = ranked.head(top).copy()
        keep = set(ranked["sink_id"].tolist())
        sinks_gdf = sinks_gdf[sinks_gdf["sink_id"].isin(keep)].reset_index(drop=True)
        at_risk = at_risk[at_risk["sink_id"].isin(keep)].reset_index(drop=True)
    print(f"      → {len(at_risk)} at-risk building(s) over {len(sinks_gdf)} kept sink(s)")

    csv_at_risk = out / "at_risk_buildings.csv"
    csv_ranked = out / "sinks_ranked.csv"
    png_path = out / "flood_risk_map.png"
    export_csv(at_risk, csv_at_risk)
    ranked.drop(columns="geometry").to_csv(csv_ranked, index=False)
    render_map(sinks_gdf, buildings, at_risk, png_path, basemap=basemap)
    produced += [csv_at_risk, csv_ranked, png_path]

    # ---- 4) Vectorize the kept sinks ----
    print(f"[4/6] Vectorizing {len(sinks_gdf)} sink(s) for VLM")
    patches = vectorize_sinks(
        sinks_gdf, rasters,
        patch_size=patch_size, normalization=normalization, decimals=decimals,
    )
    save_patches_json(patches, out / "vlm_patches.json")
    (out / "vlm_prompt.txt").write_text(
        "\n\n".join(build_prompt_block(p) for p in patches)
    )
    produced += [out / "vlm_patches.json", out / "vlm_prompt.txt"]

    # ---- 5) VLM analysis ----
    if not mock and not vlm_client.server_available(vlm_host):
        print(f"[5/6] Ollama at {vlm_host} unreachable — switching to --mock.")
        mock = True
    print(f"[5/6] VLM analysis (model={vlm_model}, mock={mock})")
    prompt_blocks = [(p.sink_id, build_prompt_block(p)) for p in patches]
    responses = vlm_client.analyze_patches(
        prompt_blocks,
        model=vlm_model, host=vlm_host,
        temperature=vlm_temperature, seed=vlm_seed,
        mock=mock, progress=True,
    )
    vlm_path = out / "vlm_responses.json"
    vlm_path.write_text(json.dumps([asdict(r) for r in responses],
                                    ensure_ascii=False, indent=2))
    produced.append(vlm_path)

    # ---- 6) Join: at-risk building × VLM analysis (per sink) ----
    print("[6/6] Joining buildings × VLM analysis")
    vlm_df = pd.DataFrame([{
        "sink_id": r.sink_id,
        "vlm_response": r.response,
        "vlm_elapsed_s": r.elapsed_s,
    } for r in responses])
    if not at_risk.empty and not vlm_df.empty:
        merged = at_risk.drop(columns="geometry").merge(vlm_df, on="sink_id", how="left")
    else:
        merged = at_risk.drop(columns="geometry").assign(vlm_response=None, vlm_elapsed_s=None)
    merged_path = out / "at_risk_buildings_with_vlm.csv"
    merged.to_csv(merged_path, index=False)
    produced.append(merged_path)
    print(f"      → {merged_path}")

    # ---- Manifest ----
    inputs: dict = {"dem": dem_path}
    if fetched_bbox is not None:
        inputs["dem_source"] = {"type": "gsi", "zoom": dem_zoom,
                                 "bbox_wgs84": list(fetched_bbox)}
    if source == "gsi" and gsi_path:
        inputs["gsi_buildings"] = gsi_path
    elif source == "osm":
        inputs["osm_buildings"] = "OpenStreetMap (Overpass) — fetched at run time"

    manifest_path = write_manifest(
        out,
        inputs=inputs,
        parameters={
            "pipeline": "3_combined",
            "backend_requested": backend,
            "backend_used": sink_info["backend_used"],
            "min_slope_deg": min_slope_deg,
            "min_depth": min_depth, "min_area_m2": min_area_m2,
            "max_depth": max_depth, "max_area_m2": max_area_m2,
            "top": top,
            "building_source": source,
            "patch_size": patch_size, "normalization": normalization,
            "decimals": decimals,
            "vlm": {
                "temperature": vlm_temperature, "seed": vlm_seed,
                **vlm_client.vlm_run_meta(model=vlm_model, host=vlm_host, mock=mock),
            },
        },
        output_files=produced,
        extra={"summary": {
            "n_sinks_total": int(sink_info["n_sinks"]),
            "n_sinks_kept": int(len(sinks_gdf)),
            "n_buildings": int(len(buildings)),
            "n_at_risk": int(len(at_risk)),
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
        description="Pipeline 3 — combined: FillSink + buildings + VLM analysis.",
    )
    add_input_flags(p)
    p.add_argument("--source", choices=("osm", "gsi"), default="osm")
    p.add_argument("--gsi-path")
    p.add_argument("--backend", choices=("auto", "richdem", "saga", "pure"), default="auto")
    p.add_argument("--min-slope", type=float, default=0.1)
    p.add_argument("--min-depth", type=float, default=0.10)
    p.add_argument("--min-area", type=float, default=50.0)
    p.add_argument("--max-depth", type=float, default=None)
    p.add_argument("--max-area", type=float, default=None)
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--basemap", action="store_true")
    p.add_argument("--patch-size", type=int, default=32, choices=(32, 64))
    p.add_argument("--normalization", default="relative_center",
                   choices=("minmax", "relative_center", "zscore"))
    p.add_argument("--decimals", type=int, default=3)
    p.add_argument("--vlm-host", default=vlm_client.DEFAULT_HOST)
    p.add_argument("--vlm-model", default=vlm_client.DEFAULT_MODEL)
    p.add_argument("--vlm-temperature", type=float, default=0.0)
    p.add_argument("--vlm-seed", type=int, default=42)
    p.add_argument("--mock", action="store_true")
    args = p.parse_args()

    run(
        args.dem, args.out_dir,
        bbox_wgs84=resolve_bbox(args), dem_zoom=args.dem_zoom,
        source=args.source, gsi_path=args.gsi_path,
        min_depth=args.min_depth, min_area_m2=args.min_area,
        max_depth=args.max_depth, max_area_m2=args.max_area,
        backend=args.backend, min_slope_deg=args.min_slope,
        top=args.top, basemap=args.basemap,
        patch_size=args.patch_size, normalization=args.normalization,
        decimals=args.decimals,
        vlm_host=args.vlm_host, vlm_model=args.vlm_model,
        vlm_temperature=args.vlm_temperature, vlm_seed=args.vlm_seed,
        mock=args.mock,
    )


if __name__ == "__main__":
    main()
