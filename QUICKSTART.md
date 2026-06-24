# Flood-Risk Detector — Test Kit Quickstart

このパッケージには **3 つのテストサイト用の前処理済み DEM・建物データが
同梱**されています。受け取った PC で再ダウンロードは不要です。

| サイト | スラッグ | 中心座標 |
|---|---|---|
| 茨城県日立市久慈町三丁目 | `hitachi_kuji` | 36.496985°N, 140.613220°E |
| 山形県酒田市高砂三丁目 | `sakata_takasago` | 38.944065°N, 139.825337°E |
| 鹿児島県霧島市隼人町神宮六丁目 | `kirishima_hayato` | 31.750034°N, 130.745362°E |

## 必要なもの

- Linux (Ubuntu 22.04+ で動作確認) または macOS
- Python 3.10+
- インターネット接続 (**初回のみ** Python 依存ライブラリのインストール用。
  DEM や建物は同梱済みなのでネットは不要)

## 1 行セットアップ

```bash
bash setup.sh        # apt: SAGA + GDAL + PROJ + venv 作成 + pip install
```

`sudo` が無い環境では下記を手動：

```bash
# システムパッケージ (要 sudo) — SAGA は QGIS 互換 FillSink に必須
sudo apt-get install -y saga gdal-bin libgdal-dev libproj-dev libgeos-dev libspatialindex-dev

# Python 仮想環境
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 実行

```bash
# 同梱データだけで完結する 3 サイト一括解析 (DEM ダウンロード不要)
python3 analyze_sites.py
```

5–10 分で 3 サイト × {検出 + 画像 + レポート} が出ます。

```
prefetch/<slug>/elevation_with_sinks.png   ← 色別標高図 + ハイルシェード + 検出窪地
prefetch/<slug>/sinks.geojson              ← ベクタ出力 (QGIS で開ける)
prefetch/<slug>/depth.tif                  ← 深さラスタ
prefetch/<slug>/report.txt                 ← 全窪地の座標 + GSI 検索リンク
prefetch/<slug>/site.json                  ← 入力メタデータ
```

## 別の地点を追加したい

```bash
# DEM + 建物を取得 (国土地理院から自動)。インターネット必須
python3 prefetch_test_sites.py    # SITES = [...] を編集してから実行

python3 analyze_sites.py          # 自動で全サイトを再解析
```

## 配布済みデータの中身

`prefetch/<slug>/` 直下に：
- `dem_utm.tif`   — GSI dem5a_png z15 (5 m 写真測量) を UTM 投影した GeoTIFF
- `dem_mercator.tif` — Web メルカトル中間生成物 (再現性確認用、削除可)
- `buildings.geojson` — OpenStreetMap 建物フットプリント
- `site.json` — 入力メタデータ (中心座標、bbox、DEM 解像度など)

これらが同梱されているため、**配布先 PC でのネットアクセスは依存ライブラリ
インストール時のみ**。GSI への二重ダウンロードは発生しません。

## クラウド配布したい場合

`prefetch/` ディレクトリを丸ごと S3 / GCS / GitHub Releases にアップロード
する。受け取り側は `download_data.py` で取得：

```bash
export DATA_BASE_URL="https://your-bucket.s3.amazonaws.com/flood_risk_v1"
python3 download_data.py
```

## 手法

`analyze_sites.py` の手法ブロックと、各 `report.txt` の冒頭にあります。
要約：**Wang & Liu (2006) Priority-Flood 充填法**、SAGA `ta_preprocessor 4`
バックエンド、QGIS の "Fill sinks (Wang & Liu)" と同一バイナリ。

## トラブル

| 症状 | 原因 / 対処 |
|---|---|
| `backend_used=pure` と出る | SAGA がインストールされていない。`sudo apt install saga` で QGIS 互換に |
| 日本語が文字化け | `sudo apt install fonts-noto-cjk` |
| `ModuleNotFoundError: rasterio` | `pip install -r requirements.txt` を venv 内で再実行 |
| 文字化けの mojibake が PNG タイトルに出る | matplotlib のフォントキャッシュ更新: `rm -rf ~/.cache/matplotlib` |
