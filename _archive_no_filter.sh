#!/bin/bash
set -e
cd /home/msi/flood_risk_detector
# 候補①(全凹地)モードの結果を _nofilter サフィックスで退避
# 通常モード再実行で map_overlay_with_sinks.png が上書きされるため
for d in hitachi_kuji sakata_takasago kirishima_hayato; do
    if [ -f "prefetch/$d/map_overlay_with_sinks.png" ]; then
        mv "prefetch/$d/map_overlay_with_sinks.png" "prefetch/$d/map_overlay_nofilter.png"
    fi
    if [ -f "prefetch/$d/map_and_mask.png" ]; then
        mv "prefetch/$d/map_and_mask.png" "prefetch/$d/map_and_mask_nofilter.png"
    fi
    if [ -f "prefetch/$d/target_sinks.geojson" ]; then
        mv "prefetch/$d/target_sinks.geojson" "prefetch/$d/target_sinks_nofilter.geojson"
    fi
done
ls prefetch/hitachi_kuji/ | grep -E "map|target"
