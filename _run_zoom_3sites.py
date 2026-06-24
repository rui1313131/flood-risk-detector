"""3地域 zoom 版に GSI ベクタタイル建物を適用して再実行"""
from pathlib import Path
import json
import shutil
import rasterio
from _gsi_vector_buildings import load_gsi_vector_buildings
from analyze_sites import analyse_site

for slug in ("hitachi_kuji_zoom", "sakata_takasago_zoom", "kirishima_hayato_zoom"):
    site = Path("prefetch") / slug
    print(f"\n======== {slug} ========")
    bk = site / "buildings_osm.geojson.bak"
    cur = site / "buildings.geojson"
    if cur.exists() and not bk.exists():
        shutil.copy2(cur, bk)
        print(f"  OSM 退避: {bk}")
    info = json.loads((site / "site.json").read_text())
    with rasterio.open(site / "dem_utm.tif") as src:
        crs = str(src.crs)
    print(f"  bbox: {info['bbox_wgs84']}  half_side: {info.get('half_side_deg')}")
    gdf = load_gsi_vector_buildings(info["bbox_wgs84"], crs)
    out = site / "buildings_gsi_vector.geojson"
    gdf.to_file(out, driver="GeoJSON")
    print(f"  GSI 建物 {len(gdf)} 棟 -> {out}")
    shutil.copy2(out, cur)
    analyse_site(site)
