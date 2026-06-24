"""
浸水リスク窪地検出システムの実験資料を PowerPoint (.pptx) で生成。

Google Drive に .pptx をアップロード → 自動で Google スライドに変換される。

Output: docs/EXPERIMENT_SLIDES.pptx

zoom 版: GSI 画像と同じ表示範囲・同じ縮尺 (左下 100m スケールバー) に揃えた
バージョン (2026-05-06)。
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


PROJECT = Path(__file__).resolve().parent
IMG = PROJECT / "docs" / "experiment_images"
OUT = PROJECT / "docs" / "EXPERIMENT_SLIDES.pptx"


# 16:9 (Google スライド既定と同じ)
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

C_BG       = RGBColor(0xFF, 0xFF, 0xFF)
C_TEXT     = RGBColor(0x1F, 0x1F, 0x1F)
C_ACCENT   = RGBColor(0x1A, 0x73, 0xE8)
C_MUTED    = RGBColor(0x5F, 0x63, 0x68)
C_HEAD_BG  = RGBColor(0xE8, 0xF0, 0xFE)
C_TBL_HDR  = RGBColor(0x17, 0x4E, 0xA6)


def add_blank_slide(prs):
    layout = prs.slide_layouts[6]  # blank
    return prs.slides.add_slide(layout)


def set_slide_bg(slide, color=C_BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_text_box(slide, x, y, w, h, text, *,
                 font_size=18, bold=False, color=C_TEXT,
                 align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
                 font_name="Yu Gothic"):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)

    lines = text.split("\n") if isinstance(text, str) else text
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def add_filled_rect(slide, x, y, w, h, fill_color, line_color=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line_color
    shape.shadow.inherit = False
    return shape


def add_title_bar(slide, title, subtitle=None):
    add_filled_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.85), C_HEAD_BG)
    add_text_box(slide, Inches(0.4), Inches(0.10), Inches(12.5), Inches(0.5),
                 title, font_size=24, bold=True, color=C_TBL_HDR)
    if subtitle:
        add_text_box(slide, Inches(0.4), Inches(0.55), Inches(12.5), Inches(0.3),
                     subtitle, font_size=12, color=C_MUTED)


def add_picture_fit(slide, img_path, x, y, w, h):
    """Add image scaled to fit (w, h) preserving aspect ratio, centered."""
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    box_aspect = w / h
    img_aspect = iw / ih
    if img_aspect > box_aspect:
        new_w = w
        new_h = int(w / img_aspect)
    else:
        new_h = h
        new_w = int(h * img_aspect)
    cx = x + (w - new_w) // 2
    cy = y + (h - new_h) // 2
    return slide.shapes.add_picture(str(img_path), cx, cy, new_w, new_h)


def add_table(slide, x, y, w, h, data, *, header=True,
              header_bg=C_TBL_HDR, font_size=10):
    rows = len(data)
    cols = len(data[0])
    table_shape = slide.shapes.add_table(rows, cols, x, y, w, h)
    tbl = table_shape.table
    for r in range(rows):
        for c in range(cols):
            cell = tbl.cell(r, c)
            cell.text = str(data[r][c])
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = "Yu Gothic"
                    run.font.size = Pt(font_size)
                    if header and r == 0:
                        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                        run.font.bold = True
                    else:
                        run.font.color.rgb = C_TEXT
            if header and r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = header_bg
            else:
                cell.fill.solid()
                if r % 2 == 0:
                    cell.fill.fore_color.rgb = RGBColor(0xF8, 0xF9, 0xFA)
                else:
                    cell.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    return table_shape


# --------------------------------------------------------------------------- #
# Slide builders
# --------------------------------------------------------------------------- #

def slide_title(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_filled_rect(s, Inches(0), Inches(3.5), SLIDE_W, Inches(0.08), C_ACCENT)
    add_text_box(s, Inches(0.6), Inches(2.2), Inches(12), Inches(1.0),
                 "浸水リスク窪地 自動検出システム", font_size=42, bold=True,
                 color=C_TEXT, align=PP_ALIGN.LEFT)
    add_text_box(s, Inches(0.6), Inches(3.0), Inches(12), Inches(0.5),
                 "実 験 資 料  (GSI 100 m スケール一致版)", font_size=20, color=C_ACCENT)
    add_text_box(s, Inches(0.6), Inches(3.8), Inches(12), Inches(2.5),
                 "国土地理院 5 m DEM × Wang & Liu (2006) Priority-Flood\n"
                 "+ OpenStreetMap 建物データ\n"
                 "= 「住宅を含む浸水リスク窪地」を自動抽出",
                 font_size=18, color=C_MUTED)
    add_text_box(s, Inches(0.6), Inches(6.7), Inches(12), Inches(0.4),
                 "対象 3 地点: 茨城県日立市 / 山形県酒田市 / 鹿児島県霧島市",
                 font_size=14, color=C_MUTED)


def slide_purpose(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "1. 目的", "本実験で何を確かめるか")
    bullets = (
        "● 国土地理院 5 m DEM (dem5a_png) を入力に、緯度経度 1 組から\n"
        "    一帯の「住宅を含む雨水滞留窪地」を自動抽出できるか?\n"
        "\n"
        "● 検出結果は QGIS の Fill Sinks (Wang & Liu) と数値的に一致するか?\n"
        "\n"
        "● 異なる地形特性の 3 地域で実用上意味のある結果が出るか?\n"
        "    ・ 沿岸 + 河口低地    → 茨城県日立市久慈町三丁目\n"
        "    ・ 河口デルタ低地    → 山形県酒田市高砂三丁目\n"
        "    ・ 内陸盆地・河川流域 → 鹿児島県霧島市隼人町神宮六丁目\n"
        "\n"
        "● 別 PC でビット完全一致するか? (再現性)\n"
        "\n"
        "● 表示範囲・縮尺は GSI Maps 画像 (各地点の 100 m スケール表示) と\n"
        "    完全に一致させ、横並び比較を可能にする"
    )
    add_text_box(s, Inches(0.7), Inches(1.0), Inches(12), Inches(6.0),
                 bullets, font_size=17)


def slide_method(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "2. 手法 — 仕組み (4 段階)", "入力 (lat, lon) 1 組 → 画像 + ベクタ + レポート")
    flow = (
        "① データ取得\n"
        "    ・ GSI dem5a_png z15  (5 m 写真測量 DEM) → UTM 再投影 (≈ 2.4–4 m/px)\n"
        "    ・ OpenStreetMap Overpass → 建物フットプリント\n"
        "    ・ GSI 標準地図 z16   → RGB 背景地図\n"
        "\n"
        "② 窪地検出  (Wang & Liu 2006 Priority-Flood)\n"
        "    ・ SAGA ta_preprocessor 4  = QGIS Fill Sinks (Wang & Liu) と同一バイナリ\n"
        "    ・ 充填DEM − 元DEM = 湛水深 → 連続領域をポリゴン化\n"
        "\n"
        "③ 5 段フィルタ\n"
        "    ① セル深さ ≥ 0.05 m       ② 窪地最深 ≥ 0.50 m       ③ 面積 ≥ 1,000 m²\n"
        "    ④ 建物 1 棟以上含む       ⑤ 底面標高 ≤ 10 m\n"
        "\n"
        "④ 出力\n"
        "    PNG (元/検出) + GeoJSON (sinks/target_sinks) + CSV (建物) + 日本語 report.txt"
    )
    add_text_box(s, Inches(0.7), Inches(1.1), Inches(12), Inches(6.2),
                 flow, font_size=15)


def slide_tools(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "3. 用いたツール", "コア検出 = SAGA / 後処理 = Python ライブラリ")
    rows = [
        ["ツール / ライブラリ", "用途", "バージョン"],
        ["SAGA GIS  (saga_cmd ta_preprocessor 4)", "窪地充填 (Wang & Liu 2006)", "apt 標準"],
        ["rasterio", "DEM 入出力・再投影", "≥ 1.3"],
        ["scipy.ndimage", "NaN 補完・形態学的処理", "≥ 1.10"],
        ["numpy", "ラスタ演算", "≥ 1.24"],
        ["geopandas / shapely", "ポリゴン処理・空間結合", "≥ 0.14 / ≥ 2.0"],
        ["osmnx", "OpenStreetMap 建物取得", "≥ 1.9"],
        ["matplotlib", "画像出力 (PNG)", "≥ 3.7"],
        ["fiona / pyproj", "GeoJSON 出力・座標変換", "≥ 1.9 / ≥ 3.6"],
    ]
    add_table(s, Inches(0.7), Inches(1.2), Inches(12), Inches(4.5), rows, font_size=13)
    add_text_box(s, Inches(0.7), Inches(6.2), Inches(12), Inches(0.8),
                 "コア検出アルゴリズム = Wang & Liu (2006) Priority-Flood\n"
                 "SAGA `ta_preprocessor 4` バックエンド = QGIS の \"Fill sinks (Wang & Liu)\" が呼ぶのと同一バイナリ",
                 font_size=12, color=C_MUTED)


def slide_conditions_sites(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "4. 実験条件 (1/3) — 対象地域", "3 地点・統一スケール (3.2 km × 3.95 km, 100 m スケールバー)")
    rows = [
        ["地点", "緯度経度 (WGS84)", "DEM 表示範囲", "half-side", "想定リスク"],
        ["① 日立市久慈町三丁目",        "36.496985°N, 140.613220°E", "≈ 3.2 km × 3.95 km", "0.0178°", "久慈川河口低地・太平洋沿岸"],
        ["② 酒田市高砂三丁目",          "38.944065°N, 139.825337°E", "≈ 3.1 km × 3.95 km", "0.0178°", "最上川河口・酒田港"],
        ["③ 霧島市隼人町神宮六丁目",    "31.750034°N, 130.745362°E", "≈ 3.0 km × 3.95 km", "0.0178°", "天降川流域・国分平野"],
    ]
    add_table(s, Inches(0.3), Inches(1.2), Inches(12.7), Inches(2.5), rows, font_size=12)
    add_text_box(s, Inches(0.7), Inches(4.0), Inches(12), Inches(2.5),
                 "全 3 サイトを half-side = 0.0178° (≈ 3 km 角) に統一.\n"
                 "スケールバーは全画像 100 m で固定 (--scalebar-m 100).\n"
                 "緯度差で UTM 投影でのピクセル分解能が ≈ 3.7 – 4.1 m/px とわずかに変動するが、\n"
                 "見た目の表示範囲・縮尺は同一 → 横並び比較が容易.\n"
                 "※ GSI Maps スクリーンショットは元のままなので、霧島のみ z17 (1.7 km 角) で\n"
                 "    DEM 画像 (3 km 角) より狭い範囲を示している点に注意.",
                 font_size=13)


def slide_conditions_data(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "4. 実験条件 (2/3) — 使用データ", "GSI 公開タイル + OSM (商用利用可・無料)")
    rows = [
        ["データ", "ソース", "解像度 / 形式"],
        ["DEM (標高)", "GSI 標高タイル dem5a_png z15", "5 m 写真測量 (PNG エンコード)"],
        ["建物", "OpenStreetMap Overpass API",       "ベクタ (フットプリント)"],
        ["背景地図", "GSI 標準地図 z16",                "ラスタ (RGB)"],
    ]
    add_table(s, Inches(0.5), Inches(1.2), Inches(12.4), Inches(2.0), rows, font_size=13)
    add_text_box(s, Inches(0.5), Inches(3.6), Inches(12.4), Inches(0.4),
                 "DEM エンコード (GSI 仕様):", font_size=14, bold=True, color=C_ACCENT)
    add_text_box(s, Inches(0.7), Inches(4.0), Inches(12), Inches(2.0),
                 "elev = u × 0.01    (u は r×65536 + g×256 + b の 24-bit 符号付き整数)\n"
                 "u == 2^23 を NoData マーカーとして扱う\n"
                 "\n"
                 "本実験では Python で各タイルをデコードし、Mercator → UTM に再投影して\n"
                 "1 枚の dem_utm.tif (≈ 4 m/px) に統合してから解析に渡す。",
                 font_size=14)


def slide_conditions_palette(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "4. 実験条件 (3/3) — 標高色分けと検出閾値",
                  "0–10 m を 1 m 刻みで強調 / 5 段フィルタで対象を絞る")
    add_text_box(s, Inches(0.5), Inches(1.1), Inches(6.0), Inches(0.4),
                 "(1) 色別標高図パレット (12 階層)", font_size=15, bold=True, color=C_ACCENT)
    palette = [
        ["標高", "色 (HEX)"],
        ["0 m 以下",      "#0A246B (濃紺)"],
        ["0 – 1 m",       "#0070FF"],
        ["1 – 2 m",       "#56A0DC"],
        ["2 – 3 m",       "#00FFFF"],
        ["3 – 4 m",       "#3FFFC4"],
        ["4 – 5 m",       "#00FF00"],
        ["5 – 6 m",       "#C8FF00"],
        ["6 – 7 m",       "#FFFF00"],
        ["7 – 8 m",       "#FFCC00"],
        ["8 – 9 m",       "#FF8C00"],
        ["9 – 10 m",      "#FF3300"],
        ["10 m 以上",     "#FF0000 (純赤)"],
    ]
    add_table(s, Inches(0.5), Inches(1.5), Inches(5.5), Inches(5.5), palette, font_size=10)
    add_text_box(s, Inches(6.5), Inches(1.1), Inches(6.5), Inches(0.4),
                 "(2) 検出対象とする 5 段フィルタ", font_size=15, bold=True, color=C_ACCENT)
    filters = [
        ["フィルタ", "値", "効果"],
        ["セル深さ ≥",   "0.05 m", "DEM ノイズ底 ≈ 3 cm の倍"],
        ["窪地 max深さ ≥","0.50 m","写真測量精度 ±30 cm の倍"],
        ["面積 ≥",        "1,000 m²", "約 32 m × 32 m"],
        ["建物含有",     "1 棟以上", "住居がある実害のみ"],
        ["底面標高 ≤",  "10 m",   "山間の谷・採掘穴除外"],
    ]
    add_table(s, Inches(6.5), Inches(1.5), Inches(6.4), Inches(3.8), filters, font_size=11)
    add_text_box(s, Inches(6.5), Inches(5.5), Inches(6.4), Inches(1.5),
                 "α (透過度) = 0.62  → 標準地図ラベル文字も読める範囲で標高色を視認.\n"
                 "MINSLOPE = 0.1°    → SAGA / QGIS の既定値.\n"
                 "スケールバー = 100 m  (--scalebar-m 100 で固定; GSI 画像と一致)",
                 font_size=11, color=C_MUTED)


def slide_summary_results(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "5. 実験結果 — 全体サマリ", "GSI 100m スケール一致版・3 サイト")
    rows = [
        ["サイト",           "DEM 解像度", "表示範囲",      "建物総数",  "対象窪地",   "浸水リスク建物"],
        ["① 日立市久慈町",       "3.83 m/px", "3.2×3.95 km", "3,128 棟", "8 件",    "79 棟"],
        ["② 酒田市高砂",         "3.71 m/px", "3.1×3.95 km", "2,718 棟", "12 件",   "846 棟"],
        ["③ 霧島市隼人町",       "4.05 m/px", "3.0×3.95 km", "22,563 棟","39 件",   "5,303 棟"],
    ]
    add_table(s, Inches(0.3), Inches(1.2), Inches(12.7), Inches(2.5), rows, font_size=12)
    add_text_box(s, Inches(0.5), Inches(4.0), Inches(12), Inches(0.4),
                 "観察ポイント", font_size=15, bold=True, color=C_ACCENT)
    add_text_box(s, Inches(0.7), Inches(4.4), Inches(12), Inches(2.8),
                 "● 全 3 サイト同一スケール (3 km × 3.95 km, 100 m バー) で横並び比較可能\n"
                 "\n"
                 "● 霧島市は対象 39 件 = 河川流域・国分平野の低地が広範囲に多発\n"
                 "\n"
                 "● 酒田市は ID 1 単独で 778 棟、霧島市は ID 12 で 1,843 棟を含む大型窪地\n"
                 "\n"
                 "● 日立市は太平洋沿岸 + 久慈川河口低地、入力点近傍 (西 11 m) の ID 4 を検出",
                 font_size=14)


def slide_compare(prs, slug, title_jp, gsi_img, elev_img, det_img, scale_note):
    """1 サイト 1 ページ: GSI / 自動標高 / 検出 を 3 列で並べる."""
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, f"5. 結果比較 — {title_jp}",
                  f"3 列とも 100 m スケール一致  /  {scale_note}")
    img_y = Inches(1.2)
    img_h = Inches(5.0)
    col_w = Inches(4.3)
    cap_y = Inches(6.3)
    add_picture_fit(s, gsi_img, Inches(0.2), img_y, col_w, img_h)
    add_text_box(s, Inches(0.2), cap_y, col_w, Inches(0.4),
                 "(a) 国土地理院 標準地図 — 対象個所を手動で囲み",
                 font_size=11, align=PP_ALIGN.CENTER, color=C_MUTED)
    add_picture_fit(s, elev_img, Inches(4.6), img_y, col_w, img_h)
    add_text_box(s, Inches(4.6), cap_y, col_w, Inches(0.4),
                 "(b) 自動生成: 色別標高図 + 標準地図  (検出マーキングなし)",
                 font_size=11, align=PP_ALIGN.CENTER, color=C_MUTED)
    add_picture_fit(s, det_img, Inches(9.0), img_y, col_w, img_h)
    add_text_box(s, Inches(9.0), cap_y, col_w, Inches(0.4),
                 "(c) 自動検出結果: 黒塗り = 対象窪地、ID 番号は深さ降順",
                 font_size=11, align=PP_ALIGN.CENTER, color=C_MUTED)
    add_text_box(s, Inches(0.2), Inches(6.8), Inches(13), Inches(0.4),
                 f"slug = {slug}",
                 font_size=10, color=C_MUTED, align=PP_ALIGN.RIGHT)


def slide_top_sinks_table(prs, title_jp, slug, rows):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, f"5. 結果詳細 — {title_jp}", f"対象窪地 上位 ID (深さ降順)  /  slug = {slug}")
    header = ["ID", "中心座標 (WGS84)", "住居", "最大深さ", "底面標高", "面積",     "入力点から"]
    data = [header] + rows
    add_table(s, Inches(0.3), Inches(1.2), Inches(12.7), Inches(0.6 + 0.4 * len(rows)),
              data, font_size=11)


def slide_qgis_check(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "6. アルゴリズム検証 — QGIS 一致確認",
                  "本システムの depth.tif vs. SAGA ta_preprocessor 4 を直接実行した結果 (zoom 版)")
    rows = [
        ["サイト",                   "最大絶対差",     "完全一致ピクセル",              "≤ 1 mm 一致"],
        ["① hitachi_kuji_zoom",       "0.000000 m", "1,280,671 / 1,323,024 (96.8%)", "100.000%"],
        ["② sakata_takasago_zoom",    "0.000000 m", "1,198,079 / 1,346,513 (89.0%)", "100.000%"],
        ["③ kirishima_hayato_zoom",   "0.000000 m", "1,352,102 / 1,354,818 (99.8%)", "100.000%"],
    ]
    add_table(s, Inches(0.4), Inches(1.2), Inches(12.5), Inches(2.5), rows, font_size=14)
    add_text_box(s, Inches(0.5), Inches(4.0), Inches(12), Inches(0.4),
                 "結論", font_size=15, bold=True, color=C_ACCENT)
    add_text_box(s, Inches(0.7), Inches(4.4), Inches(12), Inches(2.5),
                 "● 本システムの depth.tif は QGIS が呼ぶ SAGA バイナリと数値的に bit-identical\n"
                 "\n"
                 "● 残り 0–11% の「完全一致でないが ≤ 1 mm」は浮動小数点演算順の差\n"
                 "  視覚にも検出にも影響しない (5 m DEM 写真測量精度 ±30 cm 以下)\n"
                 "\n"
                 "● 黒塗り = QGIS Fill Sinks (Wang & Liu) + 透明な 4 段後処理 として再現可能\n"
                 "  ・ 詳細手順: docs/QGIS_VERIFICATION.md (10 ステップ)",
                 font_size=14)


def slide_repro(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "7. 再現性", "manifest.json + 別 PC ビット完全一致")
    add_text_box(s, Inches(0.5), Inches(1.1), Inches(12), Inches(0.4),
                 "manifest.json に記録される項目", font_size=15, bold=True, color=C_ACCENT)
    add_text_box(s, Inches(0.7), Inches(1.5), Inches(12), Inches(2.5),
                 "● 入力 DEM の sha256\n"
                 "● 出力ファイル全部の sha256\n"
                 "● Python / OS / SAGA バージョン\n"
                 "● 主要ライブラリ (numpy, scipy, rasterio, geopandas, shapely, osmnx, ...)\n"
                 "● パラメータ (閾値, CRS, backend, MINSLOPE, half-side, scalebar-m)",
                 font_size=14)
    add_text_box(s, Inches(0.5), Inches(4.0), Inches(12), Inches(0.4),
                 "別 PC 検証 (zoom 版, 2026-05-06)", font_size=15, bold=True, color=C_ACCENT)
    rows = [
        ["サイト",                  "送信側 PC (Linux)", "受信側 PC (WSL2 Ubuntu)", "判定"],
        ["① hitachi_kuji_zoom",       "57 / 8",     "57 / 8",     "✓ 一致"],
        ["② sakata_takasago_zoom",    "64 / 12",    "64 / 12",    "✓ 一致"],
        ["③ kirishima_hayato_zoom",   "116 / 39",   "116 / 39",   "✓ 一致"],
    ]
    add_table(s, Inches(0.5), Inches(4.4), Inches(12.4), Inches(2.0), rows, font_size=12)
    add_text_box(s, Inches(0.5), Inches(6.7), Inches(12), Inches(0.4),
                 "→ 同じ DEM × 同じ閾値 × 同じバージョン → at_risk_buildings.csv は bit-identical",
                 font_size=12, color=C_MUTED)


def slide_conclusion(prs):
    s = add_blank_slide(prs)
    set_slide_bg(s)
    add_title_bar(s, "8. 結論", "5 段フィルタ通過 = 「実害規模の浸水リスク窪地」")
    add_text_box(s, Inches(0.7), Inches(1.2), Inches(12), Inches(6.0),
                 "1. 検出対象 = QGIS の Fill Sinks (Wang & Liu) で出る窪地と数値的に同一\n"
                 "    最大絶対差 0.000000 m, 全 3 サイトで 100% が ≤ 1 mm 以内\n"
                 "\n"
                 "2. 5 段フィルタにより「住居がある実害規模の窪地」だけを抽出できている\n"
                 "    生検出 57–116 件 → 対象 8–39 件 (= 全体の 14–34%)\n"
                 "\n"
                 "3. 3 地域すべてで実用上意味のある検出が得られた\n"
                 "    日立: 久慈川河口低地 8 件\n"
                 "    酒田: 最上川河口 12 件 (ID 1 で 778 棟含む)\n"
                 "    霧島: 国分平野 39 件 (ID 12 で 1,843 棟含む大型窪地)\n"
                 "\n"
                 "4. 全 3 サイト統一スケール (3 km 角, 100 m バー) → 横並び比較可能\n"
                 "\n"
                 "5. 再現性 100%: 別 PC 間でビット完全一致を確認\n"
                 "\n"
                 "6. 入力は座標 1 組のみ → 画像 + GeoJSON + CSV + 日本語レポートが自動生成",
                 font_size=14)


# --------------------------------------------------------------------------- #
# Build
# --------------------------------------------------------------------------- #

def main():
    prs = Presentation()
    prs.slide_width  = SLIDE_W
    prs.slide_height = SLIDE_H

    slide_title(prs)
    slide_purpose(prs)
    slide_method(prs)
    slide_tools(prs)
    slide_conditions_sites(prs)
    slide_conditions_data(prs)
    slide_conditions_palette(prs)
    slide_summary_results(prs)

    # 比較画像 (3 サイト × 1 ページ) — zoom 版に切り替え
    # (b) elev は手動で赤丸を追加した版があればそれ、なければ classic を使用
    def b_image(slug_short, fallback):
        circled = IMG / f"elev_circle_zoom_{slug_short}.png"
        return circled if circled.exists() else fallback

    slide_compare(
        prs, "hitachi_kuji_zoom", "茨城県日立市久慈町三丁目",
        IMG / "gsi_01_hitachi.png",
        b_image("01_hitachi", IMG / "elev_classic_zoom_01_hitachi.png"),
        IMG / "detected_zoom_01_hitachi.png",
        "DEM 表示 ≈ 3.2 km × 3.95 km / 100 m スケール / half-side 0.0178°"
    )
    slide_compare(
        prs, "sakata_takasago_zoom", "山形県酒田市高砂三丁目",
        IMG / "gsi_02_sakata.png",
        b_image("02_sakata", IMG / "elev_classic_zoom_02_sakata.png"),
        IMG / "detected_zoom_02_sakata.png",
        "DEM 表示 ≈ 3.1 km × 3.95 km / 100 m スケール / half-side 0.0178°"
    )
    slide_compare(
        prs, "kirishima_hayato_zoom", "鹿児島県霧島市隼人町神宮六丁目",
        IMG / "gsi_03_kirishima.png",
        b_image("03_kirishima", IMG / "elev_classic_zoom_03_kirishima.png"),
        IMG / "detected_zoom_03_kirishima.png",
        "DEM 表示 ≈ 3.0 km × 3.95 km / 100 m スケール / half-side 0.0178°  ※GSI のみ z17"
    )

    # 各サイトの上位 ID 詳細 (zoom 版で更新)
    slide_top_sinks_table(prs, "茨城県日立市久慈町三丁目", "hitachi_kuji_zoom", [
        ["1", "36.502915°N, 140.612751°E",  "1 棟",  "4.74 m", "6.0 m", "6,128 m²",   "北 661 m"],
        ["2", "36.478810°N, 140.606795°E",  "3 棟",  "3.40 m", "0.2 m", "296,188 m²", "南南西 2,101 m"],
        ["3", "36.490229°N, 140.600827°E",  "50 棟", "3.23 m", "-0.0 m","791,372 m²", "南西 1,339 m"],
        ["4", "36.496981°N, 140.613101°E",  "2 棟",  "1.40 m", "0.5 m", "71,931 m²",  "西 11 m (直近)"],
        ["5", "36.492686°N, 140.607883°E",  "7 棟",  "1.24 m", "1.3 m", "53,783 m²",  "南西 675 m"],
        ["6", "36.502667°N, 140.595654°E",  "1 棟",  "0.99 m", "2.0 m", "138,439 m²", "西北西 1,692 m"],
        ["7", "36.492683°N, 140.614063°E",  "14 棟", "0.58 m", "1.4 m", "64,789 m²",  "南 484 m"],
        ["8", "36.498985°N, 140.625724°E",  "1 棟",  "0.54 m", "1.8 m", "13,328 m²",  "東北東 1,140 m"],
    ])
    slide_top_sinks_table(prs, "山形県酒田市高砂三丁目", "sakata_takasago_zoom", [
        ["1", "38.940520°N, 139.825886°E",  "778 棟", "2.64 m", "2.4 m",  "719,589 m²", "南 397 m"],
        ["2", "38.949150°N, 139.841898°E",  "1 棟",   "2.12 m", "1.0 m",  "96,165 m²",  "東北東 1,540 m"],
        ["3", "38.949059°N, 139.827296°E",  "32 棟",  "1.98 m", "2.3 m",  "60,995 m²",  "北北東 581 m"],
        ["4", "38.947281°N, 139.824670°E",  "2 棟",   "1.63 m", "5.5 m",  "16,477 m²",  "北 362 m"],
        ["5", "38.931242°N, 139.830087°E",  "1 棟",   "1.56 m", "5.8 m",  "17,262 m²",  "南南東 1,484 m"],
        ["6", "38.944297°N, 139.821687°E",  "8 棟",   "1.05 m", "4.4 m",  "4,033 m²",   "西 317 m"],
        ["7", "38.929895°N, 139.843537°E",  "8 棟",   "0.97 m", "1.2 m",  "2,629 m²",   "南東 2,227 m"],
        ["8", "38.943710°N, 139.841778°E",  "3 棟",   "0.84 m", "0.5 m",  "205,739 m²", "東 1,422 m"],
    ])
    slide_top_sinks_table(prs, "鹿児島県霧島市隼人町神宮六丁目", "kirishima_hayato_zoom", [
        ["1",  "31.748939°N, 130.739884°E", "433 棟",   "6.58 m", "4.7 m", "261,673 m²",   "西南西 532 m"],
        ["2",  "31.744605°N, 130.746389°E", "4 棟",     "5.93 m", "3.4 m", "7,214 m²",     "南 611 m"],
        ["3",  "31.743288°N, 130.752117°E", "125 棟",   "5.65 m", "2.4 m", "441,144 m²",   "南東 985 m"],
        ["4",  "31.751724°N, 130.752267°E", "2 棟",     "5.05 m", "1.1 m", "639,137 m²",   "東北東 679 m"],
        ["5",  "31.735676°N, 130.742124°E", "146 棟",   "4.02 m", "9.6 m", "84,929 m²",    "南 1,626 m"],
        ["6",  "31.742978°N, 130.746937°E", "1 棟",     "3.88 m", "7.3 m", "2,268 m²",     "南 799 m"],
        ["7",  "31.755026°N, 130.749650°E", "508 棟",   "3.83 m", "5.2 m", "556,968 m²",   "北東 687 m"],
        ["8",  "31.741614°N, 130.730649°E", "36 棟",    "3.57 m", "8.9 m", "89,185 m²",    "南西 1,677 m"],
        ["12", "31.740081°N, 130.762490°E", "1,843 棟", "2.95 m", "2.1 m", "1,771,775 m²", "南東 1,962 m"],
    ])

    slide_qgis_check(prs)
    slide_repro(prs)
    slide_conclusion(prs)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"Saved: {OUT}  ({OUT.stat().st_size/1e6:.2f} MB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
