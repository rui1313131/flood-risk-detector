#!/bin/bash
# 桜島広域だけ NO_ELEV_CAP=1 で再実行
# (通常モードの 10m 標高上限だと桜島火口 1100m は拾えないため)
set -e
cd /home/msi/flood_risk_detector
source .venv/bin/activate

SITE="kagoshima_wide"
DIR="prefetch/$SITE"

# 通常モード結果を _housing サフィックスで退避
echo "=== Step 1: 通常モード結果を退避 ==="
for f in map_overlay_with_sinks.png map_and_mask.png target_sinks.geojson report.txt elevation_gsi_classic.png; do
    if [ -f "$DIR/$f" ]; then
        base="${f%.*}"
        ext="${f##*.}"
        # _housing が既に存在する場合はスキップ（再実行時の上書き防止）
        if [ ! -f "$DIR/${base}_housing.${ext}" ]; then
            mv "$DIR/$f" "$DIR/${base}_housing.${ext}"
            echo "  $f → ${base}_housing.${ext}"
        else
            rm "$DIR/$f"
            echo "  $f → 削除 (_housing 既存)"
        fi
    fi
done

# NO_ELEV_CAP=1 NO_HOUSING_FILTER=1 で桜島だけ実行（火口=標高1100m級 + 住宅なし
# を拾うため両フラグ必要。第3回ゼミ高嶋先生 Q18「住宅あろうがなかろうが
# 全凹地を出させた絵」「桜島火口まで全部拾うはず」直結）
echo
echo "=== Step 2: NO_HOUSING_FILTER=1 NO_ELEV_CAP=1 で桜島広域実行 ==="
NO_HOUSING_FILTER=1 NO_ELEV_CAP=1 python -c "
from pathlib import Path
from analyze_sites import analyse_site
result = analyse_site(Path('$DIR'))
import json
print(json.dumps(result, indent=2, ensure_ascii=False))
"

# 結果を _no_elev_cap サフィックスで退避（次回 prefetch 全体再実行の上書き回避）
echo
echo "=== Step 3: NO_ELEV_CAP 結果を _no_elev_cap で保存 ==="
for f in map_overlay_with_sinks.png map_and_mask.png target_sinks.geojson report.txt elevation_gsi_classic.png; do
    if [ -f "$DIR/$f" ]; then
        base="${f%.*}"
        ext="${f##*.}"
        cp "$DIR/$f" "$DIR/${base}_no_elev_cap.${ext}"
        echo "  $f → ${base}_no_elev_cap.${ext}"
    fi
done

echo
echo "=== 完了 ==="
ls -la "$DIR/" | grep -E "(map_|target_sinks|report)"
