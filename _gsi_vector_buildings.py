"""GSI 公式ベクタタイル experimental_bvmap から建物レイヤを取得して
GeoDataFrame にする。OSM の網羅率に頼らず GSI 公式の建物データを使う。

ベース URL: https://cyberjapandata.gsi.go.jp/xyz/experimental_bvmap/{z}/{x}/{y}.pbf
レイヤ名:    building
ズーム:      4〜16 (z17 は z16 にオーバーズーム表示)
形式:        Mapbox Vector Tile (.pbf)
出典: https://maps.gsi.go.jp/development/vt.html
"""
from __future__ import annotations
from pathlib import Path
import io
import urllib.request
import gzip
import mercantile
import mapbox_vector_tile
import geopandas as gpd
from shapely.geometry import shape as shp_shape, Polygon, MultiPolygon
from shapely.affinity import affine_transform
import json

GSI_VT_URL = "https://cyberjapandata.gsi.go.jp/xyz/experimental_bvmap/{z}/{x}/{y}.pbf"
TILE_EXTENT = 4096  # MVT 内部座標解像度（標準）


def _fetch_tile(z: int, x: int, y: int) -> bytes:
    url = GSI_VT_URL.format(z=z, x=x, y=y)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (kiyaku-flood-research)",
        "Accept-Encoding": "gzip",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
    return data


def _mvt_to_mercator_polys(decoded: dict, layer_name: str,
                          tile_bbox_merc: tuple[float, float, float, float]):
    """MVT のタイル内座標 (0..4096) は EPSG:3857 (WebMercator) 上に定義されて
    いる。線形変換で WebMercator メートル座標に変換してポリゴン返す。

    mapbox-vector-tile 2.x の decode() は **デフォルトで y_coord_down=False**
    (y 上向き、GeoJSON 標準)。よって y は反転せず (+sy) + miny でそのまま
    乗せる。-sy で反転すると 2 回反転したことになって南北逆転する。"""
    if layer_name not in decoded:
        return []
    feats = decoded[layer_name]["features"]
    minx, miny, maxx, maxy = tile_bbox_merc
    sx = (maxx - minx) / TILE_EXTENT
    sy = (maxy - miny) / TILE_EXTENT
    polys = []
    for f in feats:
        geom_raw = f.get("geometry")
        if not geom_raw:
            continue
        try:
            g = shp_shape(geom_raw)
        except Exception:
            continue
        if g.is_empty:
            continue
        # アフィン変換: タイル内座標(y 上向き) → WebMercator メートル(y 上向き)
        # [a, b, d, e, xoff, yoff]
        g2 = affine_transform(g, [sx, 0, 0, sy, minx, miny])
        if g2.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        polys.append({"geometry": g2, "ftCode": f.get("properties", {}).get("ftCode")})
    return polys


def load_gsi_vector_buildings(bounds_wgs84, target_crs, zoom=16,
                              ft_codes=(3101, 3111)):
    """WGS84 bbox → GSI ベクタタイルから建物レイヤを取得して GeoDataFrame.

    ft_codes: 採用する地物コードのタプル
      3101 普通建物（住宅・ビル）← 既定で採用
      3111 堅ろう建物（コンクリ建築）← 既定で採用
      3102 普通無壁舎（屋根のみ：駐車場・ガソリンスタンド・農業ハウス）← 除外
      3112 堅ろう無壁舎（駅プラットフォーム等）← 除外
    住宅地だけ拾うため、無壁舎（壁がない屋根のみ構造物）はデフォルト除外。
    """
    minx, miny, maxx, maxy = bounds_wgs84
    tiles = list(mercantile.tiles(minx, miny, maxx, maxy, zoom))
    print(f"GSI vector tiles to fetch (z={zoom}): {len(tiles)} tiles")

    all_polys = []
    for i, t in enumerate(tiles):
        try:
            data = _fetch_tile(t.z, t.x, t.y)
        except Exception as e:
            print(f"  ⚠ tile {t.z}/{t.x}/{t.y} 取得失敗: {e}")
            continue
        if not data:
            continue
        try:
            decoded = mapbox_vector_tile.decode(data)
        except Exception as e:
            print(f"  ⚠ tile {t.z}/{t.x}/{t.y} デコード失敗: {e}")
            continue
        tb = mercantile.xy_bounds(t)  # WebMercator (EPSG:3857) bbox
        polys = _mvt_to_mercator_polys(decoded, "building",
                                       (tb.left, tb.bottom, tb.right, tb.top))
        all_polys.extend(polys)
        if (i+1) % 20 == 0:
            print(f"  tiles: {i+1}/{len(tiles)}  buildings so far: {len(all_polys)}")
    print(f"取得建物総数: {len(all_polys)}")

    if not all_polys:
        return gpd.GeoDataFrame(columns=["building_id","source","ftCode","geometry"],
                                geometry="geometry", crs=target_crs)
    # ジオメトリは EPSG:3857 (WebMercator) 上 → target CRS (DEM の UTM) に変換
    gdf = gpd.GeoDataFrame(all_polys, crs="EPSG:3857")
    gdf = gdf.to_crs(target_crs)
    before = len(gdf)
    gdf = gdf[gdf["ftCode"].isin(ft_codes)].reset_index(drop=True)
    print(f"  ftCode フィルタ {ft_codes}: {before} → {len(gdf)} 件")
    gdf["building_id"] = [f"gsi_vt_{i}" for i in range(len(gdf))]
    gdf["source"] = "gsi_vector_building"
    return gdf[["building_id","source","ftCode","geometry"]].reset_index(drop=True)


if __name__ == "__main__":
    # 日立 zoom で試す
    site = Path("prefetch/hitachi_kuji_zoom")
    info = json.loads((site / "site.json").read_text())
    bbox = info["bbox_wgs84"]
    print(f"site: {info['slug']}  bbox: {bbox}")
    import rasterio
    with rasterio.open(site / "dem_utm.tif") as src:
        crs = str(src.crs)
    gdf = load_gsi_vector_buildings(bbox, crs)
    print(f"GeoDataFrame: {len(gdf)} 行 / CRS {gdf.crs}")
    out = site / "buildings_gsi_vector.geojson"
    gdf.to_file(out, driver="GeoJSON")
    print(f"保存: {out}  ({out.stat().st_size:,} bytes)")
    if not gdf.empty:
        print(f"面積範囲: {gdf.area.min():.0f} - {gdf.area.max():.0f} m²")
        print(f"ftCode 別: {gdf['ftCode'].value_counts().head().to_dict()}")
