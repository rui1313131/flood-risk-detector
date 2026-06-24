#!/bin/bash
set -e
cd /home/msi/flood_risk_detector
for d in hitachi_kuji sakata_takasago kirishima_hayato; do
    if [ -f "prefetch/$d/map_overlay_with_sinks.png" ]; then
        mv "prefetch/$d/map_overlay_with_sinks.png" "prefetch/$d/map_overlay_housing.png"
    fi
    if [ -f "prefetch/$d/map_and_mask.png" ]; then
        mv "prefetch/$d/map_and_mask.png" "prefetch/$d/map_and_mask_housing.png"
    fi
    if [ -f "prefetch/$d/target_sinks.geojson" ]; then
        mv "prefetch/$d/target_sinks.geojson" "prefetch/$d/target_sinks_housing.geojson"
    fi
done
ls prefetch/hitachi_kuji/ | grep -E "map|target"
