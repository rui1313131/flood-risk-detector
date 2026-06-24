#!/bin/bash
set -e
cd /home/msi/flood_risk_detector
source .venv/bin/activate

for SITE in hitachi_kuji sakata_takasago kirishima_hayato; do
  echo
  echo "========================================"
  echo "  $SITE"
  echo "========================================"
  DIR="prefetch/$SITE"

  # OSM 退避
  if [ -f "$DIR/buildings.geojson" ] && [ ! -f "$DIR/buildings_osm.geojson.bak" ]; then
    cp "$DIR/buildings.geojson" "$DIR/buildings_osm.geojson.bak"
  fi

  # GSI ベクタタイル取得
  python << PY
from pathlib import Path
import json, rasterio
from _gsi_vector_buildings import load_gsi_vector_buildings
site = Path('$DIR')
info = json.loads((site / 'site.json').read_text())
with rasterio.open(site / 'dem_utm.tif') as src:
    crs = str(src.crs)
gdf = load_gsi_vector_buildings(info['bbox_wgs84'], crs)
out = site / 'buildings_gsi_vector.geojson'
gdf.to_file(out, driver='GeoJSON')
print(f'  GSI 建物 {len(gdf)} 棟 -> {out}')
PY

  # buildings.geojson 差し替え + 再実行
  cp "$DIR/buildings_gsi_vector.geojson" "$DIR/buildings.geojson"
  python -c "
from pathlib import Path
from analyze_sites import analyse_site
analyse_site(Path('$DIR'))
"
done

echo
echo "=== 全完了 ==="
for SITE in hitachi_kuji sakata_takasago kirishima_hayato; do
  echo "-- $SITE --"
  ls -la "prefetch/$SITE/map_overlay_with_sinks.png" | awk '{print $5, $9}'
done
