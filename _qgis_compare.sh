#!/bin/bash
set -e
cd /home/msi/flood_risk_detector
source .venv/bin/activate

echo "================================================================"
echo "QGIS (= SAGA Fill Sinks Wang&Liu) vs 本システム depth.tif 比較"
echo "================================================================"

for SITE in hitachi_kuji sakata_takasago kirishima_hayato; do
    echo
    echo "=== $SITE ==="
    DEM="prefetch/$SITE/dem_utm.tif"
    OURS="prefetch/$SITE/depth.tif"
    FILLED="/tmp/saga_filled_${SITE}.sdat"

    if [ ! -f "$DEM" ]; then echo "  DEM 無し: $DEM"; continue; fi
    if [ ! -f "$OURS" ]; then echo "  depth.tif 無し: $OURS"; continue; fi

    # SAGA を素で呼ぶ (= QGIS の Fill Sinks Wang&Liu と同一バイナリ)
    saga_cmd ta_preprocessor 4 \
        -ELEV "$DEM" \
        -FILLED "$FILLED" \
        -MINSLOPE 0.1 > /tmp/saga_log.txt 2>&1

    python3 - <<PY
import rasterio, numpy as np
with rasterio.open("$DEM") as src:
    dem = src.read(1).astype("float64")
    nodata = src.nodata
with rasterio.open("${FILLED%.sdat}.sdat") as src:
    filled = src.read(1).astype("float64")
with rasterio.open("$OURS") as src:
    ours = src.read(1).astype("float64")
    ours_nodata = src.nodata

# QGIS 等価の depth = SAGA Fill - 元 DEM
qgis_depth = filled - dem

# NoData マスク
valid = np.isfinite(dem) & np.isfinite(filled)
if nodata is not None:
    valid &= (dem != nodata)
if ours_nodata is not None:
    valid &= (ours != ours_nodata)

diff = np.abs(qgis_depth[valid] - ours[valid])
print(f"  形状        : DEM={dem.shape}  ours={ours.shape}")
print(f"  有効ピクセル: {valid.sum():,} / {valid.size:,}")
print(f"  max |diff|  : {diff.max():.6f} m")
print(f"  mean |diff| : {diff.mean():.6f} m")
print(f"  median |diff|: {np.median(diff):.6f} m")
print(f"  diff > 1mm  : {(diff > 0.001).sum():,} pixels ({(diff > 0.001).mean()*100:.3f}%)")
print(f"  diff > 1cm  : {(diff > 0.01).sum():,} pixels ({(diff > 0.01).mean()*100:.3f}%)")
if diff.max() < 0.001:
    print(f"  ✅ bit-identical (差 < 1mm)")
elif diff.max() < 0.01:
    print(f"  🟡 ほぼ一致 (差 < 1cm)")
else:
    print(f"  ⚠️  差あり、要検証")
PY
done

echo
echo "================================================================"
echo "完了"
echo "================================================================"
