# 凹み地形検出パイプライン 仕様書 (2026-06-24 時点)

## 実行環境 (実測値)

| 項目 | 値 |
|---|---|
| OS | Linux 6.6.87.2-microsoft-standard-WSL2-x86_64 (Ubuntu on WSL2) |
| Python | 3.12.3 |
| SAGA GIS | 9.3.1 |
| 作業ディレクトリ | `/home/msi/flood_risk_detector/` |

## Python ライブラリ (実バージョン)

`importlib.metadata.version()` で実測:

| パッケージ | バージョン |
|---|---|
| numpy | 2.4.4 |
| geopandas | 1.1.3 |
| shapely | 2.1.2 |
| rasterio | 1.5.0 |
| osmnx | 2.1.0 |
| scipy | 1.17.1 |
| matplotlib | 3.10.9 |
| pyproj | 3.7.2 |
| mapbox-vector-tile | 2.2.0 |
| mercantile | 1.2.1 |
| Pillow | 12.2.0 |

## ソースコード sha256 (2026-06-24 時点)

| ファイル | sha256 先頭 16 文字 |
|---|---|
| analyze_sites.py | `c22bb95fd209c53a` |
| sink_detection.py | `477af3ae5dd303e0` |
| building_loader.py | `3faa6ce23d3a1681` |
| _gsi_vector_buildings.py | `1fccfbd4eb404825` |
| prefetch_test_sites.py | `36f918014bf3b03b` |
| basemap_fetcher.py | `98c0a59edc2b3a1c` |
| dem_fetcher.py | `40f0e319dca766fb` |
| flood_analysis.py | `040374677ba05b5f` |

## 検出パラメータ (analyze_sites.py 定数, 2026-06-24 時点)

| 定数 | 値 | 単位 | 意味 |
|---|---|---|---|
| `SINK_MIN_DEPTH` | 0.05 | m | セル単位の包含しきい値 (深さがこれ未満のセルはポリゴンに含めない) |
| `SINK_MIN_MAX_DEPTH` | 0.50 | m | 窪地単位 (最深点がこれ未満の窪地は丸ごと捨てる) |
| `SINK_MIN_AREA` | 1000.0 | m² | 窪地単位 (約 32 m × 32 m 以上) |
| `SINK_BACKEND` | "saga" | - | Wang & Liu 充填法のバックエンド |
| `SINK_MAX_BASE_ELEV_M` | 10.0 | m | 底面標高上限 (高地の凹地を除外) |
| min_slope (SAGA) | 0.1 | 度 | Fill Sinks の傾斜保持パラメータ |

## 環境変数フラグ

| 変数 | 効果 |
|---|---|
| `NO_HOUSING_FILTER=1` | 住宅条件をスキップ (全凹地を target に採用) |
| `NO_ELEV_CAP=1` | 標高上限を 10m → 1e9m に実質無効化 (高地凹地も採用) |

## データ源

### DEM (標高データ)

| 項目 | 値 |
|---|---|
| 提供元 | 国土地理院 (GSI) |
| レイヤ | `dem5a_png` |
| ズーム | z15 |
| 粒度 | 5m (写真測量) |
| 取得 URL | `https://cyberjapandata.gsi.go.jp/xyz/dem5a_png/{z}/{x}/{y}.png` |
| 取得コード | `dem_fetcher.py` |

### 標準地図 (ベースマップ)

| 項目 | 値 |
|---|---|
| 提供元 | 国土地理院 (GSI) |
| レイヤ | std |
| ズーム | z16 |
| 形式 | ラスタタイル (PNG) |
| 取得 URL | `https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png` |
| 取得コード | `basemap_fetcher.py` |
| 参照系 | EPSG:3857 (WebMercator) → 各サイトの UTM に reproject |

### 建物データ (今回 2026-06-24 改善版)

| 項目 | 値 |
|---|---|
| 提供元 | 国土地理院 (GSI) |
| データ種別 | 公式ベクタタイル experimental_bvmap |
| ズーム | z16 |
| 形式 | Mapbox Vector Tile (.pbf) |
| 取得 URL | `https://cyberjapandata.gsi.go.jp/xyz/experimental_bvmap/{z}/{x}/{y}.pbf` |
| レイヤ | `building` |
| 採用 ftCode | 3101 普通建物, 3111 堅ろう建物 |
| 除外 ftCode | 3102 普通無壁舎 (屋根のみ), 3112 堅ろう無壁舎 |
| 取得コード | `_gsi_vector_buildings.py` |
| デコーダ | mapbox-vector-tile 2.2.0 (decode デフォルト `y_coord_down=False`) |
| 座標系変換 | MVT タイル内座標 (0..4096, y上向き) → アフィン変換で EPSG:3857 → to_crs() で 各サイトの UTM |
| 出典 | https://maps.gsi.go.jp/development/vt.html |

### 建物データ (5/13 第2回ゼミ時点。比較参考)

| 項目 | 値 |
|---|---|
| 提供元 | OpenStreetMap |
| 取得ライブラリ | osmnx 2.1.0 |
| タグ | `{"building": True}` |
| 取得コード | `building_loader.py:load_buildings_osm()` |

## 座標系

| 用途 | EPSG | 説明 |
|---|---|---|
| 入力 (緯度経度) | 4326 | WGS84 |
| タイル配信 | 3857 | WebMercator (球体半径 6378137 m) |
| 解析・表示 | サイトごとの UTM | 日立/酒田: 32654 (UTM Zone 54N), 霧島: 32652 (UTM Zone 52N) |

## アルゴリズム呼び出し連鎖

```
analyze_sites.py main()
└─ analyse_site(site_dir)
   ├─ detect_sinks(dem_path, backend="saga", min_slope_deg=0.1, ...)  ← sink_detection.py
   │  └─ saga_cmd ta_preprocessor 4 -ELEV ... -FILLED ... -MINSLOPE 0.1
   ├─ load_buildings_for_dem(dem_bounds, dem_crs, source="osm")  ← building_loader.py
   │  └─ osmnx.features_from_polygon(polygon, tags={"building": True})
   │  ※ 6/24 以降は GSI ベクタタイルを別途取得して buildings.geojson を差し替え
   ├─ find_at_risk_buildings(sinks_gdf, bld, rasters)  ← flood_analysis.py
   ├─ [住宅条件 + 標高条件 + 画像端カット] で target_sinks 確定
   ├─ render_classic_with_basemap()  → elevation_gsi_classic.png
   ├─ render_basemap_only()          → basemap_only.png
   ├─ render_layered_with_basemap()  → map_overlay_with_sinks.png  (本命)
   ├─ render_and_mask_with_basemap() → map_and_mask.png
   └─ write_report()                 → report.txt
```

## 検出条件の判定式

### 凹地 (sink) を「対象」として採用する条件

```
凹地 IS target ⇔
    sinks.max_depth >= 0.50       (SINK_MIN_MAX_DEPTH)
  ∧ sinks.area_m2  >= 1000        (SINK_MIN_AREA)
  ∧ sinks.base_elev <= 10.0       (SINK_MAX_BASE_ELEV_M)
  ∧ ∃ b ∈ buildings: b ∩ sinks ≠ ∅   (住宅含む)
  ∧ sinks ⊂ view_bbox             (画像 bbox に完全包含)
  ∧ sinks ∩ boundary(view_bbox) = ∅  (画像端 touching なし)
```

### 建物を「凹地内の建物 (赤塗り対象)」として採用する条件

```
建物 IS in_sink ⇔
    buildings.intersects(∪ target_sinks)
```

`intersects` = 交差判定。`within` (完全包含) ではないため、凹地の境界線上にまたがる建物 (凹地の縁の家) も含む。
