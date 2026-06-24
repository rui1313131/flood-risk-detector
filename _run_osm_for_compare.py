"""OSM 版 buildings に一時的に差し替えて 3 地域 zoom で render。
GSI 版と建物データ源だけが違う画像を作って pptx 比較用に保存。
"""
from pathlib import Path
import shutil
from analyze_sites import analyse_site

ROOT = Path("/home/msi/flood_risk_detector/prefetch")
SITES = ["hitachi_kuji_zoom", "sakata_takasago_zoom", "kirishima_hayato_zoom"]

# Step 1: GSI 版を退避、OSM 版を buildings.geojson に
for slug in SITES:
    d = ROOT / slug
    gsi = d / "buildings.geojson"
    osm = d / "buildings_osm.geojson.bak"
    gsi_save = d / "buildings_gsi_current.geojson"
    if gsi.exists():
        shutil.copy2(gsi, gsi_save)
    if osm.exists():
        shutil.copy2(osm, gsi)
        print(f"  {slug}: OSM 版に差し替え")
    else:
        print(f"  ⚠ {slug}: OSM bak がない")

# Step 2: OSM 版で render
out_imgs = {}
for slug in SITES:
    print(f"\n=== {slug} (OSM 版) ===")
    analyse_site(ROOT / slug)
    src = ROOT / slug / "map_overlay_with_sinks.png"
    dst_main = ROOT / slug / "map_overlay_with_sinks_OSM.png"
    if src.exists():
        shutil.copy2(src, dst_main)
        out_imgs[slug] = dst_main

# Step 3: GSI 版に戻す + render しなおして GSI 版画像を再生成
print("\n=== GSI 版に戻して再 render ===")
for slug in SITES:
    d = ROOT / slug
    gsi_save = d / "buildings_gsi_current.geojson"
    if gsi_save.exists():
        shutil.copy2(gsi_save, d / "buildings.geojson")
    analyse_site(d)
    src = d / "map_overlay_with_sinks.png"
    dst_gsi = d / "map_overlay_with_sinks_GSI.png"
    if src.exists():
        shutil.copy2(src, dst_gsi)
        print(f"  {slug}: GSI 版画像 = {dst_gsi}")

print("\n=== 完了 ===")
for slug in SITES:
    osm_img = ROOT / slug / "map_overlay_with_sinks_OSM.png"
    gsi_img = ROOT / slug / "map_overlay_with_sinks_GSI.png"
    print(f"  {slug}:")
    print(f"    OSM: {osm_img.exists()}  size={osm_img.stat().st_size if osm_img.exists() else 0}")
    print(f"    GSI: {gsi_img.exists()}  size={gsi_img.stat().st_size if gsi_img.exists() else 0}")
