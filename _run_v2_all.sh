#!/bin/bash
# 2026-06-24 v2: 凹地全体塗り + 建物赤可視化 + 標準地図のみ（色別標高なし）
# 4地域実行（既存3地域は通常モード、桜島は NO_HOUSING_FILTER=1 NO_ELEV_CAP=1）
set -e
cd /home/msi/flood_risk_detector
source .venv/bin/activate

# 旧版を _v1 サフィックスで退避（前回比較用）
echo "=== Step 1: 旧版退避 ==="
for d in hitachi_kuji sakata_takasago kirishima_hayato kagoshima_wide; do
    for f in map_overlay_with_sinks.png map_and_mask.png elevation_gsi_classic.png; do
        if [ -f "prefetch/$d/$f" ]; then
            base="${f%.*}"
            ext="${f##*.}"
            if [ ! -f "prefetch/$d/${base}_v1.${ext}" ]; then
                cp "prefetch/$d/$f" "prefetch/$d/${base}_v1.${ext}"
            fi
        fi
    done
done

# 既存3地域: 通常モード（住宅条件 + 標高≤10m）
echo
echo "=== Step 2: 既存3地域 通常モード ==="
python analyze_sites.py 2>&1 | grep -E "===|対象|FAIL"

# 桜島だけ NO_HOUSING_FILTER=1 NO_ELEV_CAP=1 で再実行（火口を見るため）
echo
echo "=== Step 3: 桜島 NO_HOUSING_FILTER=1 NO_ELEV_CAP=1 ==="
# 通常モードで生成された桜島の結果（4件）を退避してから NO_ELEV_CAP=1 を実行
for f in map_overlay_with_sinks.png map_and_mask.png target_sinks.geojson report.txt; do
    if [ -f "prefetch/kagoshima_wide/$f" ]; then
        base="${f%.*}"
        ext="${f##*.}"
        mv "prefetch/kagoshima_wide/$f" "prefetch/kagoshima_wide/${base}_housing_v2.${ext}"
    fi
done

NO_HOUSING_FILTER=1 NO_ELEV_CAP=1 python -c "
from pathlib import Path
from analyze_sites import analyse_site
result = analyse_site(Path('prefetch/kagoshima_wide'))
import json
print(json.dumps(result, indent=2, ensure_ascii=False))
" 2>&1 | grep -E "===|対象|n_target|FAIL"

# 桜島 NO_ELEV_CAP 結果を _no_elev_cap_v2 で保存
for f in map_overlay_with_sinks.png map_and_mask.png target_sinks.geojson report.txt; do
    if [ -f "prefetch/kagoshima_wide/$f" ]; then
        base="${f%.*}"
        ext="${f##*.}"
        cp "prefetch/kagoshima_wide/$f" "prefetch/kagoshima_wide/${base}_no_elev_cap_v2.${ext}"
    fi
done

echo
echo "=== 完了 ==="
for d in hitachi_kuji sakata_takasago kirishima_hayato kagoshima_wide; do
    echo "-- $d --"
    ls -la "prefetch/$d/" | grep "map_overlay_with_sinks" | awk '{print $5, $9}'
done
