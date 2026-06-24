"""
VLM 画像テスト — 標準地図 / 色別標高図から凹み地形の座標を出力させる。

目的
----
    * Vision LLM (Gemma 3 multimodal) に地図画像を入力
    * 凹み地形 (窪地) がどこにあるかを WGS84 座標で出力させる
    * FillSink (Wang & Liu) の検出結果と突合して精度を評価

実験パターン (各サイトごと)
--------------------------
    A) elevation_gsi_classic.png  — 標準地図 + 色別標高図 overlay (検出マーキングなし)
    B) map_overlay_with_sinks.png — 上記 + FillSink 検出済み黒塗り + ID 番号

各画像の bbox (WGS84) をプロンプトに埋め込み、VLM に直接座標で返答させる。

Usage
-----
    python3 vlm_image_test.py                         # 全サイト
    python3 vlm_image_test.py --site hitachi_kuji      # 単一サイト
    python3 vlm_image_test.py --mock                   # VLM 接続なし (ドライラン)
    python3 vlm_image_test.py --model gemma3:12b       # モデル変更

出力
----
    prefetch/<slug>/vlm_image_test_results.json
    (全サイトまとめ) prefetch/vlm_image_test_summary.json
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

import geopandas as gpd

import vlm_client


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

# VLM が出す座標と FillSink 検出結果のマッチング距離しきい値 (m)
MATCH_THRESHOLD_M = 500.0
PARTIAL_THRESHOLD_M = 1000.0

# 出力トークン上限: JSON 配列が切れないよう十分に確保
NUM_PREDICT = 2048


# --------------------------------------------------------------------------- #
# Data classes
# --------------------------------------------------------------------------- #

@dataclass
class VLMDetection:
    """VLM が 1 つの凹み地形として返した検出。"""
    lat: float
    lon: float
    description: str
    confidence: str   # high / medium / low


@dataclass
class MatchResult:
    """VLM 検出 1 件と最近傍 FillSink 対象窪地の突合結果。"""
    vlm_lat: float
    vlm_lon: float
    vlm_description: str
    vlm_confidence: str
    nearest_sink_id: Optional[int]
    nearest_sink_lat: Optional[float]
    nearest_sink_lon: Optional[float]
    distance_m: Optional[float]
    match_level: str   # "match" / "partial" / "miss" / "no_sinks"


@dataclass
class ImageTestResult:
    """1 枚の画像に対するテスト結果。"""
    slug: str
    image_name: str
    image_path: str
    prompt: str
    vlm_response_raw: str
    vlm_elapsed_s: float
    detections: list[dict]
    matches: list[dict]
    n_detections: int
    n_match: int
    n_partial: int
    n_miss: int
    n_fillsink_targets: int


# --------------------------------------------------------------------------- #
# Geo helpers
# --------------------------------------------------------------------------- #

def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """2 点間の距離 (m)。"""
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# --------------------------------------------------------------------------- #
# Image encoding
# --------------------------------------------------------------------------- #

def image_to_base64(path: Path) -> str:
    """画像ファイルを base64 文字列に変換。"""
    return base64.b64encode(path.read_bytes()).decode("ascii")


# --------------------------------------------------------------------------- #
# Prompt templates
# --------------------------------------------------------------------------- #

PROMPT_CLASSIC = """\
This image is a color-coded elevation map of a region in Japan, overlaid on a \
GSI (Geospatial Information Authority of Japan) standard topographic map.

Image extent (WGS84):
  Northwest corner: {lat_max:.6f}°N, {lon_min:.6f}°E
  Southeast corner: {lat_min:.6f}°N, {lon_max:.6f}°E

Color legend (elevation in metres above sea level):
  Dark blue (#0A246B) = 0 m or below (sea / river)
  Blue (#0070FF) = 0–1 m
  Light blue (#56A0DC) = 1–2 m
  Cyan (#00FFFF) = 2–3 m
  Cyan-green (#3FFFC4) = 3–4 m
  Green (#00FF00) = 4–5 m
  Yellow-green (#C8FF00) = 5–6 m
  Yellow (#FFFF00) = 6–7 m
  Amber (#FFCC00) = 7–8 m
  Orange (#FF8C00) = 8–9 m
  Red-orange (#FF3300) = 9–10 m
  Red (#FF0000) = 10 m or above

Task: Identify areas in this image where the terrain is CONCAVE (depressed / \
lower than surrounding areas — i.e., terrain where water would accumulate if \
it rained). Look for patches of lower-elevation colors surrounded by \
higher-elevation colors.

For each depression you find, return a JSON array with objects:
[
  {{"lat": <latitude>, "lon": <longitude>, "description": "<brief terrain description>", "confidence": "high|medium|low"}}
]

Rules:
- Return ONLY the JSON array, no other text.
- Coordinates must be within the image extent shown above.
- Focus on depressions in low-elevation areas (0–10 m) where residential \
  buildings might exist.
- Ignore rivers, sea, and obvious water bodies.
- If you cannot identify any depressions, return an empty array: []
"""

PROMPT_WITH_SINKS = """\
This image is a color-coded elevation map of a region in Japan, overlaid on a \
GSI standard topographic map. BLACK filled areas with white ID numbers are \
depressions detected by a FillSink algorithm.

Image extent (WGS84):
  Northwest corner: {lat_max:.6f}°N, {lon_min:.6f}°E
  Southeast corner: {lat_min:.6f}°N, {lon_max:.6f}°E

Color legend (elevation in metres above sea level):
  Dark blue = 0 m or below, Blue = 0–1 m, Light blue = 1–2 m,
  Cyan = 2–3 m, Cyan-green = 3–4 m, Green = 4–5 m,
  Yellow-green = 5–6 m, Yellow = 6–7 m, Amber = 7–8 m,
  Orange = 8–9 m, Red-orange = 9–10 m, Red = 10 m+

Task: Look at the BLACK areas (detected depressions) and estimate the \
geographic coordinates (latitude, longitude) of EACH black depression region.

Return a JSON array:
[
  {{"lat": <latitude>, "lon": <longitude>, "description": "<what you see>", "confidence": "high|medium|low"}}
]

Rules:
- Return ONLY the JSON array, no other text.
- Coordinates must be within the image extent shown above.
- Try to identify all black depression areas visible in the image.
- If you cannot identify any, return an empty array: []
"""


# --------------------------------------------------------------------------- #
# VLM call
# --------------------------------------------------------------------------- #

def call_vlm_with_image(
    image_path: Path,
    prompt: str,
    *,
    model: str = vlm_client.DEFAULT_MODEL,
    host: str = vlm_client.DEFAULT_HOST,
    mock: bool = False,
) -> tuple[str, float]:
    """画像付きで VLM を呼び出す。"""
    if mock:
        mock_response = json.dumps([
            {"lat": 36.497, "lon": 140.613, "description": "(mock) low-lying area near river",
             "confidence": "medium"},
        ], ensure_ascii=False)
        return mock_response, 0.0

    img_b64 = image_to_base64(image_path)
    response, elapsed = vlm_client.generate(
        prompt,
        images=[img_b64],
        model=model,
        host=host,
        temperature=0.0,
        seed=42,
        num_predict=NUM_PREDICT,
    )
    return response, elapsed


# --------------------------------------------------------------------------- #
# Response parsing
# --------------------------------------------------------------------------- #

def parse_vlm_response(raw: str) -> list[VLMDetection]:
    """VLM のレスポンスから JSON 配列をパースする。"""
    # VLM はしばしば ```json ... ``` で囲むことがあるので除去
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last ``` lines
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    # 最初の [ から最後の ] までを抽出
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1 or end <= start:
        print(f"    WARNING: JSON 配列が見つかりません。応答: {text[:200]}")
        return []

    json_str = text[start:end + 1]
    try:
        items = json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"    WARNING: JSON パースエラー: {e}")
        print(f"    抽出文字列: {json_str[:300]}")
        return []

    detections = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            detections.append(VLMDetection(
                lat=float(item.get("lat", 0)),
                lon=float(item.get("lon", 0)),
                description=str(item.get("description", "")),
                confidence=str(item.get("confidence", "unknown")),
            ))
        except (ValueError, TypeError):
            continue

    return detections


# --------------------------------------------------------------------------- #
# Matching
# --------------------------------------------------------------------------- #

def match_detections(
    detections: list[VLMDetection],
    sinks_wgs84: gpd.GeoDataFrame,
) -> list[MatchResult]:
    """VLM 検出と FillSink 対象窪地を突合する。"""
    results = []

    if sinks_wgs84.empty:
        for d in detections:
            results.append(MatchResult(
                vlm_lat=d.lat, vlm_lon=d.lon,
                vlm_description=d.description, vlm_confidence=d.confidence,
                nearest_sink_id=None, nearest_sink_lat=None, nearest_sink_lon=None,
                distance_m=None, match_level="no_sinks",
            ))
        return results

    # 各窪地の重心座標を取得
    sink_centroids = []
    for _, row in sinks_wgs84.iterrows():
        c = row.geometry.centroid
        sink_centroids.append({
            "sink_id": int(row["sink_id"]),
            "lat": c.y,
            "lon": c.x,
        })

    for d in detections:
        best_dist = float("inf")
        best_sink = None
        for sc in sink_centroids:
            dist = haversine_m(d.lat, d.lon, sc["lat"], sc["lon"])
            if dist < best_dist:
                best_dist = dist
                best_sink = sc

        if best_sink is None:
            match_level = "no_sinks"
        elif best_dist <= MATCH_THRESHOLD_M:
            match_level = "match"
        elif best_dist <= PARTIAL_THRESHOLD_M:
            match_level = "partial"
        else:
            match_level = "miss"

        results.append(MatchResult(
            vlm_lat=d.lat, vlm_lon=d.lon,
            vlm_description=d.description, vlm_confidence=d.confidence,
            nearest_sink_id=best_sink["sink_id"] if best_sink else None,
            nearest_sink_lat=best_sink["lat"] if best_sink else None,
            nearest_sink_lon=best_sink["lon"] if best_sink else None,
            distance_m=best_dist if best_sink else None,
            match_level=match_level,
        ))

    return results


# --------------------------------------------------------------------------- #
# Per-image test
# --------------------------------------------------------------------------- #

def test_image(
    site_dir: Path,
    image_name: str,
    prompt_template: str,
    sinks_wgs84: gpd.GeoDataFrame,
    *,
    model: str,
    host: str,
    mock: bool,
) -> ImageTestResult:
    """1 枚の画像に対して VLM テストを実行。"""
    info = json.loads((site_dir / "site.json").read_text())
    slug = info["slug"]
    bbox = info["bbox_wgs84"]  # [west, south, east, north]

    image_path = site_dir / image_name
    if not image_path.exists():
        print(f"    SKIP: {image_path} が存在しません")
        return None

    prompt = prompt_template.format(
        lat_min=bbox[1], lat_max=bbox[3],
        lon_min=bbox[0], lon_max=bbox[2],
    )

    print(f"    画像: {image_name}")
    print(f"    bbox: N={bbox[3]:.6f}, S={bbox[1]:.6f}, W={bbox[0]:.6f}, E={bbox[2]:.6f}")

    response_raw, elapsed = call_vlm_with_image(
        image_path, prompt, model=model, host=host, mock=mock,
    )
    print(f"    VLM応答 ({elapsed:.1f}s): {response_raw[:200]}...")

    detections = parse_vlm_response(response_raw)
    print(f"    検出数: {len(detections)}")

    matches = match_detections(detections, sinks_wgs84)

    n_match = sum(1 for m in matches if m.match_level == "match")
    n_partial = sum(1 for m in matches if m.match_level == "partial")
    n_miss = sum(1 for m in matches if m.match_level == "miss")

    for m in matches:
        dist_str = f"{m.distance_m:.0f}m" if m.distance_m is not None else "N/A"
        status = {"match": "✓", "partial": "△", "miss": "✗", "no_sinks": "-"}[m.match_level]
        print(f"      {status} ({m.vlm_lat:.4f}, {m.vlm_lon:.4f}) → "
              f"sink_id={m.nearest_sink_id}, dist={dist_str}, "
              f"conf={m.vlm_confidence}, {m.vlm_description[:40]}")

    return ImageTestResult(
        slug=slug,
        image_name=image_name,
        image_path=str(image_path),
        prompt=prompt,
        vlm_response_raw=response_raw,
        vlm_elapsed_s=elapsed,
        detections=[asdict(d) for d in detections],
        matches=[asdict(m) for m in matches],
        n_detections=len(detections),
        n_match=n_match,
        n_partial=n_partial,
        n_miss=n_miss,
        n_fillsink_targets=len(sinks_wgs84),
    )


# --------------------------------------------------------------------------- #
# Per-site test
# --------------------------------------------------------------------------- #

def test_site(
    site_dir: Path,
    *,
    model: str,
    host: str,
    mock: bool,
) -> list[ImageTestResult]:
    """1 サイトに対して 2 パターンの画像テストを実行。"""
    info = json.loads((site_dir / "site.json").read_text())
    slug = info["slug"]
    print(f"\n{'='*60}")
    print(f"  サイト: {slug} ({info.get('label', '')})")
    print(f"{'='*60}")

    # FillSink 対象窪地を読み込み (WGS84 に変換)
    target_path = site_dir / "target_sinks.geojson"
    if target_path.exists():
        sinks = gpd.read_file(target_path)
        if sinks.crs and str(sinks.crs) != "EPSG:4326":
            sinks_wgs84 = sinks.to_crs(4326)
        else:
            sinks_wgs84 = sinks
        print(f"  FillSink 対象窪地: {len(sinks_wgs84)} 件")
    else:
        print(f"  WARNING: {target_path} が見つかりません。突合なしで実行します。")
        sinks_wgs84 = gpd.GeoDataFrame(columns=["sink_id", "geometry"],
                                        geometry="geometry", crs="EPSG:4326")

    results = []

    # パターン A: 検出なし画像 (色別標高図 + 標準地図)
    print(f"\n  --- パターン A: 検出なし画像 (VLM が自力で凹み地形を見つける) ---")
    r = test_image(
        site_dir, "elevation_gsi_classic.png", PROMPT_CLASSIC,
        sinks_wgs84, model=model, host=host, mock=mock,
    )
    if r is not None:
        results.append(r)

    # パターン B: 検出済み画像 (黒塗り + ID 番号つき)
    print(f"\n  --- パターン B: 検出済み画像 (VLM が黒塗りの座標を読む) ---")
    r = test_image(
        site_dir, "map_overlay_with_sinks.png", PROMPT_WITH_SINKS,
        sinks_wgs84, model=model, host=host, mock=mock,
    )
    if r is not None:
        results.append(r)

    return results


# --------------------------------------------------------------------------- #
# Summary
# --------------------------------------------------------------------------- #

def print_summary(all_results: list[ImageTestResult]) -> None:
    """全テスト結果のサマリを表示。"""
    print(f"\n{'='*60}")
    print(f"  全体サマリ")
    print(f"{'='*60}")
    print(f"  {'サイト':<25} {'画像':<30} {'検出':>4} {'✓':>3} {'△':>3} {'✗':>3} {'対象':>4}")
    print(f"  {'-'*25} {'-'*30} {'-'*4} {'-'*3} {'-'*3} {'-'*3} {'-'*4}")

    total_det, total_match, total_partial, total_miss = 0, 0, 0, 0
    for r in all_results:
        print(f"  {r.slug:<25} {r.image_name:<30} {r.n_detections:>4} "
              f"{r.n_match:>3} {r.n_partial:>3} {r.n_miss:>3} {r.n_fillsink_targets:>4}")
        total_det += r.n_detections
        total_match += r.n_match
        total_partial += r.n_partial
        total_miss += r.n_miss

    print(f"  {'-'*25} {'-'*30} {'-'*4} {'-'*3} {'-'*3} {'-'*3}")
    print(f"  {'合計':<25} {'':30} {total_det:>4} {total_match:>3} "
          f"{total_partial:>3} {total_miss:>3}")

    if total_det > 0:
        match_rate = total_match / total_det * 100
        partial_rate = (total_match + total_partial) / total_det * 100
        print(f"\n  マッチ率 (500m以内): {match_rate:.1f}%")
        print(f"  部分マッチ率 (1km以内): {partial_rate:.1f}%")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main() -> None:
    p = argparse.ArgumentParser(
        description="VLM 画像テスト — 色別標高図/標準地図から凹み地形の座標を出力させる。",
    )
    p.add_argument("--site", help="テストサイトの slug (省略で全サイト)")
    p.add_argument("--model", default=vlm_client.DEFAULT_MODEL,
                   help=f"Ollama モデル (default: {vlm_client.DEFAULT_MODEL})")
    p.add_argument("--host", default=vlm_client.DEFAULT_HOST)
    p.add_argument("--mock", action="store_true",
                   help="VLM 接続なしでドライラン")
    args = p.parse_args()

    project_root = Path(__file__).resolve().parent
    prefetch = project_root / "prefetch"

    if not prefetch.exists():
        print(f"ERROR: {prefetch} が見つかりません。先に analyze_sites.py を実行してください。")
        sys.exit(1)

    # VLM 接続確認 (mock でなければ)
    if not args.mock:
        if not vlm_client.server_available(args.host):
            print(f"WARNING: Ollama ({args.host}) に接続できません。--mock で実行しますか？")
            print(f"  → cd docker && docker compose up -d  で Ollama を起動してください。")
            print(f"  → 自動的に --mock に切り替えます。")
            args.mock = True

    # テストサイトを収集
    site_dirs = []
    for site_dir in sorted(prefetch.iterdir()):
        if not site_dir.is_dir():
            continue
        if not (site_dir / "site.json").exists():
            continue
        if site_dir.name.endswith("_zoom"):
            continue  # _zoom ディレクトリはスキップ
        if args.site and site_dir.name != args.site:
            continue
        site_dirs.append(site_dir)

    if not site_dirs:
        print(f"ERROR: テストサイトが見つかりません。{'--site=' + args.site + ' を確認してください。' if args.site else ''}")
        sys.exit(1)

    print(f"VLM 画像テスト開始")
    print(f"  モデル: {args.model}")
    print(f"  ホスト: {args.host}")
    print(f"  Mock: {args.mock}")
    print(f"  サイト数: {len(site_dirs)}")

    # 全テスト実行
    all_results: list[ImageTestResult] = []
    for site_dir in site_dirs:
        results = test_site(site_dir, model=args.model, host=args.host, mock=args.mock)
        all_results.extend(results)

        # サイト単位の結果を保存
        out_path = site_dir / "vlm_image_test_results.json"
        out_path.write_text(json.dumps(
            [asdict(r) for r in results], ensure_ascii=False, indent=2,
        ))
        print(f"\n  保存: {out_path}")

    # 全体サマリ
    print_summary(all_results)

    # 全サイトまとめを保存
    summary_path = prefetch / "vlm_image_test_summary.json"
    summary = {
        "model": args.model,
        "mock": args.mock,
        "n_sites": len(site_dirs),
        "n_tests": len(all_results),
        "results": [asdict(r) for r in all_results],
        "totals": {
            "n_detections": sum(r.n_detections for r in all_results),
            "n_match": sum(r.n_match for r in all_results),
            "n_partial": sum(r.n_partial for r in all_results),
            "n_miss": sum(r.n_miss for r in all_results),
        },
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\n全体サマリ保存: {summary_path}")
    print("Done.")


if __name__ == "__main__":
    main()
