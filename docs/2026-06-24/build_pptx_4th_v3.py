# -*- coding: utf-8 -*-
"""
2026年第4回 凹み地形ゼミ 発表資料 pptx 生成スクリプト v3 (レイアウト改善版)。

出力: C:/Users/msi/Downloads/2026年第4回凹み地形ゼミ_発表資料.pptx

v3 内 平易化 (社長 2026-06-24 追加指示 5 回目「DEPTH とか言葉使うな」):
  - 全スライドで技術用語を一般人向けに平易化、初出のみ () で技術名を補足
  - 例: SINK_MIN_AREA → 「凹地の最小面積 (SINK_MIN_AREA)」
  - 例: intersects → 「重なり判定 (intersects)」
  - 例: experimental_bvmap → 「GSI 公式の建物ベクタデータ (試験提供: experimental_bvmap)」
  - 例: shapely → 「幾何演算ライブラリ (重なり判定などの計算: shapely)」
  - 例: GeoDataFrame → 「地理データの表 (1 行 = 1 形: GeoDataFrame)」
  - コードブロック内の英字 API 名はそのまま維持

v3 内 用語・補足修正 (社長 2026-06-24 追加指示 2 回目):
  - 「網羅率」全廃 → 「OSM 比」「建物取得数」に統一
  - 9p に補記行: 「※「OSM 比」は OSM との比較値。真の全建物に対する割合は未測定」
  - 10p 末尾に「画像と数値の見え方の差」ブロック追記
  - ftCode に「地物分類コード」の補足を 10p 初出に追加、コード番号には意味を () で併記

v3 内 追加修正 (社長 2026-06-24 追加指示 3 回目):
  1. 旧 11p「改善② 画像端カット」スライドを削除 (21 → 20 枚、後続ページ番号繰り上げ)
  2. 実験条件スライドを「不変 / 可変」2 列分割表に再構成
  3. 内部ファイルパス表記 (prefetch/.../map_and_mask.png、wsl 等) を本文から全削除
  4. shapely / geopandas に補足説明を追加
  5. GitHub リンク https://github.com/rui1313131/flood-risk-detector を実験条件スライド末尾に追加
  6. ftCode（地物分類コード）の補足を実験条件スライドにも反映

v3 内 追加修正 (社長 2026-06-24 追加指示 4 回目, 実験条件 不変/可変 区分け訂正):
  - 0513.pptx slide10 の実フィルタ値抽出で、SINK_MIN_DEPTH / SINK_MIN_AREA /
    SINK_MIN_MAX_DEPTH / SINK_MAX_BASE_ELEV_M は 5/13 第2回ゼミ発表時点で既に
    同じ値が使われていたことが判明 (第3回ゼミ Q4 議事録とも整合)。
  - これら 4 パラメータと「建物 1 棟以上含む条件」を 右列「可変」→ 左列「不変」へ移動
  - 「凹地内建物の判定」は元 5/13 が depth ラスタサンプル → 今回 shapely intersects
    に変わったので、両方の手法名を併記して右列「可変」に残す

v3 内 レイアウト改善 (社長 2026-06-24 追加指示):
  1. 目次スライド (slide 2) を階層化 (L0/L1) インデント表示
  2. ヘッダー直下余白: 0.95-1.05 in → 0.85 in (詰める)
  3. 左右マージン: 0.5 in → 0.3-0.4 in に短縮
  4. 本文行間 line spacing 1.15 を全パラグラフに適用
  5. 画像周りの余白: 上 1.1 in → 1.0 in、左右 0.3 in 維持
  6. 全スライドが画面 (13.333 x 7.5 in) 内に収まることを目視前提で配置

枚数・内容 (テキスト・画像) は変更なし。
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE


# ----- 色定義 -----
HEADER_BG = RGBColor(0xB7, 0xDE, 0xE8)
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
BLACK     = RGBColor(0x00, 0x00, 0x00)
GRAY      = RGBColor(0x80, 0x80, 0x80)
CODE_BG   = RGBColor(0xF2, 0xF2, 0xF2)
LINK_BLUE = RGBColor(0x10, 0x57, 0xC2)
QUOTE_BG  = RGBColor(0xF6, 0xF6, 0xF6)
QUOTE_BAR = RGBColor(0xB0, 0xB0, 0xB0)

# ----- フォントサイズ (第3回テンプレ準拠) -----
SIZE_HEADER     = 30   # タイトル: 30pt
SIZE_BODY_BASE  = 24   # L0
INDENT_STEP     = 2    # 1 段下げで -2pt → L1=22, L2=20
SIZE_QSUB       = 22
SIZE_QUOTE      = 18
SIZE_PAGE       = 12
SIZE_SOURCE     = 11
SIZE_CODE       = 11

# ----- レイアウト共通寸法 (v3 改善) -----
LEFT_MARGIN   = Inches(0.35)
RIGHT_MARGIN  = Inches(0.35)
HEADER_H      = Inches(0.75)
BODY_TOP      = Inches(0.85)   # ヘッダー直下余白 (0.95 → 0.85)
LINE_SPACING  = 1.15

OUT_PATH = Path(r"C:/Users/msi/Downloads/2026年第4回凹み地形ゼミ_発表資料.pptx")

COMPARE_BASE = Path(r"C:/Users/msi/Downloads/compare_0513_vs_0624")
IMG_0513 = {
    "hitachi": COMPARE_BASE / "hitachi_kuji"     / "0513_detected_zoom_01_hitachi.png",
    "sakata":  COMPARE_BASE / "sakata_takasago"  / "0513_detected_zoom_02_sakata.png",
    "kiri":    COMPARE_BASE / "kirishima_hayato" / "0513_detected_zoom_03_kirishima.png",
}
IMG_0624_OVERLAY = {
    "hitachi": COMPARE_BASE / "hitachi_kuji"     / "0624_map_overlay_with_sinks.png",
    "sakata":  COMPARE_BASE / "sakata_takasago"  / "0624_map_overlay_with_sinks.png",
    "kiri":    COMPARE_BASE / "kirishima_hayato" / "0624_map_overlay_with_sinks.png",
}
IMG_0624_BASE = {
    "hitachi": COMPARE_BASE / "hitachi_kuji"     / "0624_basemap_only.png",
    "sakata":  COMPARE_BASE / "sakata_takasago"  / "0624_basemap_only.png",
    "kiri":    COMPARE_BASE / "kirishima_hayato" / "0624_basemap_only.png",
}

# 改善① OSM vs GSI 左右比較 (日立 zoom 代表例)
PREFETCH_BASE = Path(r"//wsl.localhost/Ubuntu/home/msi/flood_risk_detector/prefetch")
IMG_OSM_HITACHI = PREFETCH_BASE / "hitachi_kuji_zoom" / "map_overlay_with_sinks_OSM.png"
IMG_GSI_HITACHI = PREFETCH_BASE / "hitachi_kuji_zoom" / "map_overlay_with_sinks_GSI.png"


# ============================================================================
# 共通ヘルパ
# ============================================================================

def set_run(run, size, *, bold=False, color=BLACK, font="Yu Gothic"):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def add_header(slide, prs, title):
    """ヘッダー帯 (水色) + タイトル。"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0),
        prs.slide_width, HEADER_H,
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = HEADER_BG
    shape.line.fill.background()
    tf = shape.text_frame
    tf.margin_left = Inches(0.3)
    tf.margin_right = Inches(0.3)
    tf.margin_top = Inches(0.08)
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = title
    set_run(r, SIZE_HEADER, bold=True, color=BLACK)


def add_page_number(slide, prs, page_num):
    box = slide.shapes.add_textbox(
        prs.slide_width - Inches(1.0), prs.slide_height - Inches(0.45),
        Inches(0.8), Inches(0.4),
    )
    p = box.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = str(page_num)
    set_run(r, SIZE_PAGE, color=GRAY)


def add_q_subtitle(slide, prs, text, *, top=BODY_TOP):
    box = slide.shapes.add_textbox(
        LEFT_MARGIN, top,
        prs.slide_width - LEFT_MARGIN - RIGHT_MARGIN, Inches(0.55),
    )
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    set_run(r, SIZE_QSUB, bold=True, color=BLACK)


def add_body(slide, prs, lines, *, top=BODY_TOP, left=None,
             width=None, height=None, size=SIZE_BODY_BASE,
             indent_step=INDENT_STEP, line_spacing=LINE_SPACING,
             space_after=2):
    """lines: list of (text, indent) or (text, indent, style).
    style: "normal" | "note" | "plain"
    indent: 0 → 「● 」 24pt 太字、1 → 「・」 22pt、2 → 「  - 」 20pt
    """
    if left is None:
        left = LEFT_MARGIN
    if width is None:
        width = prs.slide_width - left - RIGHT_MARGIN
    if height is None:
        height = prs.slide_height - top - Inches(0.55)
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, item in enumerate(lines):
        if len(item) == 3:
            text, indent, style = item
        elif len(item) == 2:
            text, indent = item
            style = "normal"
        else:
            text, indent, style = item, 0, "normal"

        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.level = indent
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = line_spacing

        font_size = max(size - indent_step * indent, 12)
        bold = (indent == 0)

        if style == "note":
            bold = False
            font_size = max(font_size - 2, 11)
            prefix = ""
        elif style == "plain":
            prefix = ""
        else:
            if indent == 0:
                prefix = "● "
            elif indent == 1:
                prefix = "・"
            elif indent >= 2:
                prefix = "  - "
            else:
                prefix = ""

        r = p.add_run()
        r.text = prefix + text
        set_run(r, font_size, bold=bold, color=BLACK)
        p.space_after = Pt(space_after)


def add_quote_block(slide, prs, x, y, w, h, quotes):
    """議事録の生発言ブロック引用。"""
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    bg.fill.solid()
    bg.fill.fore_color.rgb = QUOTE_BG
    bg.line.color.rgb = QUOTE_BAR
    bg.line.width = Pt(0.5)
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, x, y, Inches(0.08), h)
    bar.fill.solid()
    bar.fill.fore_color.rgb = QUOTE_BAR
    bar.line.fill.background()

    box = slide.shapes.add_textbox(
        x + Inches(0.2), y + Inches(0.08),
        w - Inches(0.3), h - Inches(0.12),
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    first = True
    for text, source in quotes:
        if first:
            p = tf.paragraphs[0]
            first = False
        else:
            p = tf.add_paragraph()
            p.space_before = Pt(4)
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.15
        r = p.add_run()
        r.text = "「" + text + "」"
        set_run(r, SIZE_QUOTE, color=BLACK)
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.RIGHT
        p2.line_spacing = 1.0
        r2 = p2.add_run()
        r2.text = "  — " + source
        set_run(r2, SIZE_SOURCE, color=GRAY)
        p2.space_after = Pt(1)


def add_title_only(slide, prs, title, subtitle_lines):
    box = slide.shapes.add_textbox(
        Inches(0.8), Inches(2.3),
        prs.slide_width - Inches(1.6), Inches(1.6),
    )
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = title
    set_run(r, 36, bold=True, color=BLACK)

    box2 = slide.shapes.add_textbox(
        Inches(0.8), Inches(4.5),
        prs.slide_width - Inches(1.6), Inches(2.4),
    )
    tf2 = box2.text_frame
    tf2.word_wrap = True
    for i, line in enumerate(subtitle_lines):
        p = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = line
        set_run(r, 20, color=BLACK)
        p.space_after = Pt(6)


def add_image_safe(slide, prs, image_path, x, y, w, h, fig_no, caption):
    """画像が存在しなければプレースホルダ枠を出す。"""
    p = Path(str(image_path))
    if p.exists():
        slide.shapes.add_picture(str(p), x, y, w, h)
    else:
        ph = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
        ph.fill.solid()
        ph.fill.fore_color.rgb = RGBColor(0xEE, 0xEE, 0xEE)
        ph.line.color.rgb = RGBColor(0xA0, 0xA0, 0xA0)
        ph.line.width = Pt(1.0)
        tf = ph.text_frame
        tf.word_wrap = True
        para = tf.paragraphs[0]
        para.alignment = PP_ALIGN.CENTER
        r = para.add_run()
        r.text = "画像未配置"
        set_run(r, 18, bold=True, color=GRAY)

    # キャプションは画像の直下に詰める (余白 0.05 → 0.03 in)
    cap_box = slide.shapes.add_textbox(
        x, y + h + Inches(0.03), w, Inches(0.4),
    )
    tf = cap_box.text_frame
    tf.word_wrap = True
    tf.margin_top = Inches(0.0)
    tf.margin_bottom = Inches(0.0)
    pp = tf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    rr = pp.add_run()
    rr.text = f"図{fig_no} {caption}"
    set_run(rr, 14, bold=True, color=BLACK)


def add_simple_table(slide, prs, x, y, w, h, headers, rows,
                     header_size=14, body_size=14, label=None,
                     col_widths=None):
    if label:
        cap = slide.shapes.add_textbox(x, y - Inches(0.35), w, Inches(0.3))
        cp = cap.text_frame.paragraphs[0]
        cp.alignment = PP_ALIGN.LEFT
        cr = cp.add_run()
        cr.text = label
        set_run(cr, 14, bold=True, color=BLACK)

    n_rows = 1 + len(rows)
    n_cols = len(headers)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, x, y, w, h)
    tbl = tbl_shape.table

    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = int(w * cw / total)

    for i, h_text in enumerate(headers):
        cell = tbl.cell(0, i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = HEADER_BG
        cell.text_frame.clear()
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h_text
        set_run(r, header_size, bold=True, color=BLACK)

    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE
            cell.text_frame.clear()
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            set_run(r, body_size, color=BLACK)


def add_code_block(slide, prs, x, y, w, h, code_lines):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    bg.fill.solid()
    bg.fill.fore_color.rgb = CODE_BG
    bg.line.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
    bg.line.width = Pt(0.5)
    box = slide.shapes.add_textbox(
        x + Inches(0.15), y + Inches(0.08),
        w - Inches(0.25), h - Inches(0.12),
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_top = Inches(0.0)
    tf.margin_bottom = Inches(0.0)
    for i, line in enumerate(code_lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.1
        r = p.add_run()
        r.text = line
        set_run(r, SIZE_CODE, color=BLACK, font="Consolas")
        p.space_after = Pt(0)


# ============================================================================
# 本体: スライド構築
# ============================================================================

def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    pn = 0
    def next_page():
        nonlocal pn
        pn += 1
        return pn

    # ---- Slide 1: タイトル ----
    s = add_blank_slide(prs)
    add_title_only(
        s, prs,
        "2026年6月 第4回 凹み地形ゼミ経過報告",
        ["24te022 龍田 瑠唯",
         "",
         "前回開催: 2026年5月27日 (第3回)"],
    )
    add_page_number(s, prs, next_page())

    # ---- Slide 2: 目次 (階層化) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "目次")
    add_body(s, prs, [
        ("前回 (第3回 5/27) の振り返り", 0),
        ("前回の意見への回答", 0),
        ("過学習説 (松田先生)", 1),
        ("四角枠の限界 (高嶋先生)", 1),
        ("学習データ汚染 + 人手で四角枠学習案 (松田先生)", 1),
        ("アンドを取る案 (高嶋先生・松田先生) ★最重要★", 1),
        ("今回の取り組み — 選択肢① アルゴリズム改良", 0),
        ("改善① GSI 公式の建物データに切替", 1),
        ("改善① 補足 なぜ GSI か / 取りこぼしの理由", 1),
        ("改善② その他 (重なり判定 / 画像端カット / 面積昇順 / 参考画像 / 建物分類絞り)", 1),
        ("候補② 凹地 ∩ 住宅地 マスク", 0),
        ("結果 — 3 地域 (日立 / 酒田 / 霧島) zoom", 0),
        ("候補③ SAM3 (田中さんに依頼)", 0),
        ("役割分担", 0),
        ("実験条件 (パラメータ + 実バージョン)", 0),
        ("進捗状況", 0),
        ("全体ロードマップ — 現在位置", 0),
    ], space_after=1)
    add_page_number(s, prs, next_page())

    # ---- Slide 3: 前回の振り返り ----
    s = add_blank_slide(prs)
    add_header(s, prs, "前回 (2026年5月27日 第3回) の振り返り")
    add_body(s, prs, [
        ("前回テーマ: 画像を読める AI (Gemma 4 31B) でせき止め地形を四角枠で検出", 0),
        ("入力: 標準地図 + 凹地を半透明黒 (透明度 50%) で重ねた画像", 1),
        ("指示文 4 パターン (自然文 / 構造化形式 / +お手本) の比較", 1),
        ("対象 3 地域: 日立市久慈町 / 酒田市高砂 / 霧島市隼人町", 1),
        ("結果: 最良で日立 12.5% (1/8)、他は 10% 未満", 0),
        ("お手本付き (③④) が逆に正解数を下げる想定外の結果", 1),
        ("当日多くの意見を頂いたので、まず前回の意見にお答えします", 0),
    ])
    add_page_number(s, prs, next_page())

    # ---- Slide 4: 前回の意見 過学習説 (松田先生) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "前回の意見 過学習説 (松田先生)")
    add_quote_block(
        s, prs,
        LEFT_MARGIN, Inches(0.95), Inches(12.6), Inches(3.55),
        [
            ("性能リソース限界ではなく、過学習 ではないか", "松田先生"),
            ("お手本画像に過度に合わせようとして、うまく検出できなくなったように見える",
             "松田先生"),
            ("お手本が 1 枚だけは厳しい。これが過学習の原因", "松田先生"),
        ],
    )
    add_body(s, prs, [
        ("龍田受け止め: 過学習の方には思い至らなかった", 0),
        ("対応方針: お手本を 1 枚 → 複数件に増やす方向で再設計", 0),
    ], top=Inches(4.75))
    add_page_number(s, prs, next_page())

    # ---- Slide 5: 前回の意見 bbox の限界 (高嶋先生) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "前回の意見 四角枠の限界 (高嶋先生)")
    add_quote_block(
        s, prs,
        LEFT_MARGIN, Inches(0.85), Inches(12.6), Inches(2.45),
        [
            ("お手本は黒く塗った絵だけを正解として渡しているのか? bbox は付けていない?",
             "高嶋先生"),
            ("人間にもバウンディングボックスをどう付けるのが正解か分からない。VLM にも判定不能では",
             "高嶋先生"),
        ],
    )
    # 要旨 (社長ルール: 議事録引用は改変禁止、要旨は別段落で追加)
    add_body(s, prs, [
        ("要旨: 人間 (= お手本を作る側) も「凹地のどこを四角枠で囲うのが正解か」決められない", 0),
        ("→ AI に教えられないし、AI の出力も判定できない", 1),
    ], top=Inches(3.45), height=Inches(1.15))
    add_body(s, prs, [
        ("龍田回答: 四角枠は付けていない。座標は窪地中心点を指示している", 0),
        ("龍田: 座標 = 点 or 四角の角、いびつな形に合わせる調整も今後必要", 0),
        ("対応方針: 四角枠を返さず、形そのものを返す手法 (候補③ SAM3) へ寄せる", 0),
    ], top=Inches(4.7))
    add_page_number(s, prs, next_page())

    # ---- Slide 6: 前回の意見 学習データ汚染 + 人手 bbox 学習案 (松田先生) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "前回の意見 学習データ汚染 + 人手で四角枠 学習案 (松田先生)")
    add_quote_block(
        s, prs,
        LEFT_MARGIN, Inches(0.95), Inches(12.6), Inches(2.3),
        [
            ("学習に使った画像自体が、前回アルゴリズムで出力したものだから、本当に正解か分からない",
             "松田先生"),
            ("JSON テキストだけの方が正解率が高かった理由は、汚染されていない分、純粋に画像を見て当てに行けたから",
             "松田先生"),
        ],
    )
    add_quote_block(
        s, prs,
        LEFT_MARGIN, Inches(3.4), Inches(12.6), Inches(1.85),
        [
            ("高嶋先生や 1〜2年生が過去に人間の目で見つけた凹地を bbox 付きで学習させるのはどうか",
             "松田先生 (対策案)"),
            ("綺麗な学習データができる", "松田先生"),
        ],
    )
    add_body(s, prs, [
        ("龍田受け止め: 学習データが汚染されている可能性、確かに", 0),
        ("対応方針: お手本ゼロで判定 (ゼロショット)、または人手で作成した正解データに差し替え (候補③ SAM3)", 0),
    ], top=Inches(5.5))
    add_page_number(s, prs, next_page())

    # ---- Slide 7: 前回の意見 アンドを取る案 (高嶋先生・松田先生) ★最重要★ ----
    s = add_blank_slide(prs)
    add_header(s, prs, "前回の意見 アンドを取る案 (高嶋先生・松田先生) ★最重要★")
    add_quote_block(
        s, prs,
        LEFT_MARGIN, Inches(0.95), Inches(12.6), Inches(3.35),
        [
            ("凹んでいることはすでに QGIS でできる。それを VLM で住宅とかぶってるところだけ検索させたほうがいいのでは",
             "高嶋先生"),
            ("指示は『凹地と住宅のアンドを取れ』に変えるべき。人間も検証しやすい (地図を見るだけ)",
             "高嶋先生"),
            ("色付き標高図と住宅地のアンドを画像一致で取るだけでも、すごく面白い。縮尺合わせが一番大変だが、それができてるなら次に進める",
             "松田先生"),
        ],
    )
    add_body(s, prs, [
        ("龍田: アンドを取るのが一番手っ取り早い、と最初から思っていた", 0),
        ("龍田: 最初は地図がずれていたが、微調整で位置を合わせた。今は座標アンドで重ね合わせ済", 0),
        ("龍田: ただし、アルゴリズムは住居座標を無視して塗りつぶしていた。そこの改良が必要", 0),
        ("これが候補②の出典", 0),
    ], top=Inches(4.55))
    add_page_number(s, prs, next_page())

    # ---- Slide 8: 今回の取り組み (目的) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "今回の取り組み (目的)")
    add_body(s, prs, [
        ("前回の意見を踏まえ、2 つの方向で進めました", 0),
        ("候補② 凹地 ∩ 住宅地 AND マスク — 龍田担当 / 実施済", 1),
        ("候補③ SAM3 領域塗り分け — 田中さんに依頼", 1),
        ("体制方針は松田先生のご提案を踏襲", 0),
    ], top=Inches(0.85))
    add_quote_block(
        s, prs,
        LEFT_MARGIN, Inches(3.8), Inches(12.6), Inches(1.5),
        [
            ("LLM 班と QGIS 班でチームを分ける手がある", "松田先生"),
        ],
    )
    add_page_number(s, prs, next_page())

    # ---- Slide 9: 改善① GSI ベクタタイル建物への切替 (OSM vs GSI 左右並び) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "改善① 建物データを GSI 公式の建物データに切替")
    # 本文上段 (簡潔な説明)
    add_body(s, prs, [
        ("世界共有の地図データ (OSM) → GSI 公式の建物ベクタデータ (試験提供: experimental_bvmap) に切替", 0),
        ("凹地内の建物検出数 (赤塗り対象): 24 → 812 棟 (約 34 倍に増加)", 0),
        ("取得した建物総数 自体も OSM 3,128 → GSI 18,044 棟 (5.77 倍、日立の細かい地図範囲)", 1),
        ("※画像端カット後の黒塗り凹地 13 件で計算", 1, "note"),
        ("※「網羅率」ではなく OSM との比較値。真の全建物に対する割合は未測定", 1, "note"),
    ], top=Inches(0.85), height=Inches(2.15))
    # 本文下段 (画像 2 枚 横並び比較)
    img_w = Inches(6.25)
    img_h = Inches(3.85)
    y_img = Inches(3.05)
    add_image_safe(
        s, prs, IMG_OSM_HITACHI,
        Inches(0.3), y_img, img_w, img_h,
        fig_no=1, caption="OSM 版 (旧)",
    )
    add_image_safe(
        s, prs, IMG_GSI_HITACHI,
        Inches(6.78), y_img, img_w, img_h,
        fig_no=2, caption="GSI 版 (今回)",
    )
    add_page_number(s, prs, next_page())

    # ---- Slide 10 (9-bis): なぜ GSI か / 取りこぼしの理由 / 画像と数値の見え方の差 ----
    s = add_blank_slide(prs)
    add_header(s, prs, "改善① 補足 なぜ GSI 建物データか / 取りこぼしの理由")
    add_body(s, prs, [
        ("なぜ GSI 公式の建物ベクタデータを使う必要があるか", 0),
        ("標準地図のオレンジ色 (ピクセル画像) では重なり計算ができない", 1),
        ("標準地図は PNG のピクセル絵 → 個別建物を見分けられない", 2),
        ("システムは「凹地の形 と 建物の形 が重なる所」を計算で抽出", 2),
        ("そのため建物が「形」のデータで提供されている必要がある", 2),
        ("GSI 公式の建物ベクタデータが無料で配信されている", 2),
        ("それでも取りこぼしが出る理由 (データ源の限界)", 0),
        ("配信される地図の細かさは最大ズームレベル 16 まで。それ以上の細かい建物は配信されない", 1),
        ("建物の分類が「普通建物 / 堅ろう建物」のもののみ採用、「普通無壁舎 / 堅ろう無壁舎」は除外", 1),
        ("標準地図のピクセル画像と建物ベクタデータは別データ → 更新タイミングが異なる", 1),
        ("新築・解体直後は GSI 側の反映が遅延", 1),
        ("画像と数値の見え方の差", 0),
        ("個別建物は 5m メッシュ 1〜5 マス分と小さく、画像上では目で数えられない", 1),
        ("密集すると複数棟が「赤い塊1つ」に見える", 1),
        ("数値はコードが自動で数えた結果なので確実 (画像を目で数えた数ではない)", 1),
    ], top=Inches(0.85), line_spacing=1.0, space_after=0,
       size=22, indent_step=2)
    add_page_number(s, prs, next_page())

    # ---- Slide 11: 改善② その他の調整 (旧 12p、画像端カットを統合) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "改善② その他の調整")
    add_body(s, prs, [
        ("凹地内建物の判定: 一部でも触れる判定 (重なり判定) を採用", 0),
        ("完全に内側に入る判定ではなく一部でも触れる判定 → 凹地の縁の家も含む広めの条件", 1),
        ("画像端カット: 標高データの外周にかかる凹地は対象外", 0),
        ("凹地検出アルゴリズム (Wang & Liu 2006 年の手法) は外周から内側を埋める方式", 1),
        ("画像端で切れる凹地は、画像外に低地が続いている可能性があるため除外", 1),
        ("凹地 ID 番号: 面積昇順 (1 = 最小) に変更 (元は深さ降順)", 0),
        ("出力画像の構成変更", 0),
        ("凡例カラーバー削除、標準地図のみの参考画像を追加", 1),
        ("凹地を黒塗り、凹地内建物を純赤で最前面・不透明描画", 1),
    ], top=Inches(0.85))
    add_page_number(s, prs, next_page())

    # ---- Slide 12: 候補② 凹地 ∩ 住宅地 マスク (旧 13p) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "候補② 凹地 ∩ 住宅地 AND マスク")
    add_body(s, prs, [
        ("目的: AI を介さず、計算だけで「凹地 × 住宅地」を目視確認 (意見4 出典)", 0),
        ("実施内容", 0),
        ("解析スクリプトに合成画像を作る新しい関数を追加", 1),
        ("幾何演算ライブラリ shapely で凹地の形と建物の形の重なりを計算", 1),
        ("出力: 3 地域分の合成画像 (標準地図 + 凹地黒塗り + 凹地内建物 赤)", 1),
    ], top=Inches(0.85), height=Inches(3.5))
    add_simple_table(
        s, prs,
        LEFT_MARGIN, Inches(4.55), Inches(12.6), Inches(1.95),
        headers=["地域", "GSI 建物", "対象凹地 (カット後)", "凹地内建物 (重なるもの)"],
        rows=[
            ["日立市久慈町 (細かい地図範囲)", "18,044 棟", "13 件", "812 棟"],
            ["酒田市高砂 (細かい地図範囲)",  "8,277 棟",  "14 件", "1,982 棟"],
            ["霧島市隼人町 (細かい地図範囲)", "23,744 棟", "20 件", "2,699 棟"],
        ],
        header_size=13, body_size=13,
        col_widths=[3.5, 2.5, 3.0, 3.3],
        label="表1: 候補② の実測値 (2026-06-24 時点)",
    )
    add_page_number(s, prs, next_page())

    # ---- Slide 14-16: 5/13 vs 6/24 比較 (3 地域) ----
    fig_counter = 3
    for slug, region_jp in [
        ("hitachi", "日立市久慈町"),
        ("sakata",  "酒田市高砂"),
        ("kiri",    "霧島市隼人町"),
    ]:
        s = add_blank_slide(prs)
        add_header(s, prs, f"5/13 第2回 vs 6/24 改善版 — {region_jp}")
        img_w = Inches(4.18)
        img_h = Inches(4.18)
        y_img = Inches(1.0)
        gap = Inches(0.12)
        x0 = Inches(0.3)
        x1 = x0 + img_w + gap
        x2 = x1 + img_w + gap
        add_image_safe(
            s, prs, IMG_0513[slug],
            x0, y_img, img_w, img_h,
            fig_no=fig_counter, caption="5/13 第2回ゼミ時点",
        )
        fig_counter += 1
        add_image_safe(
            s, prs, IMG_0624_BASE[slug],
            x1, y_img, img_w, img_h,
            fig_no=fig_counter, caption="6/24 標準地図のみ (参考)",
        )
        fig_counter += 1
        add_image_safe(
            s, prs, IMG_0624_OVERLAY[slug],
            x2, y_img, img_w, img_h,
            fig_no=fig_counter, caption="6/24 凹地黒塗り + 凹地内建物 赤",
        )
        fig_counter += 1
        add_page_number(s, prs, next_page())

    # ---- Slide 17: 候補③ SAM3 (田中さんに依頼) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "候補③ SAM3 で領域を塗り分け")
    add_body(s, prs, [
        ("SAM3 を田中さんに依頼 (2026-06-23)", 0),
        ("Meta 社の領域塗り分け AI、四角枠ではなく形そのもの (ピクセル単位の領域) を返す", 0),
        ("位置付け: 前回 AI (Gemma 4 31B) で四角枠検出 (前回ベスト 12.5%) の代替案", 0),
    ], top=Inches(0.85))

    sam3_url = "https://ai.meta.com/research/sam3/"
    link_box = s.shapes.add_textbox(
        LEFT_MARGIN, Inches(3.1),
        prs.slide_width - LEFT_MARGIN - RIGHT_MARGIN, Inches(0.5),
    )
    link_tf = link_box.text_frame
    link_tf.word_wrap = True
    link_p = link_tf.paragraphs[0]
    link_p.alignment = PP_ALIGN.LEFT
    link_label_run = link_p.add_run()
    link_label_run.text = "公式ページ: "
    set_run(link_label_run, 14, bold=False, color=BLACK)
    link_url_run = link_p.add_run()
    link_url_run.text = sam3_url
    set_run(link_url_run, 14, bold=False, color=LINK_BLUE)
    link_url_run.hyperlink.address = sam3_url

    add_page_number(s, prs, next_page())

    # ---- Slide 18: 役割分担 ----
    s = add_blank_slide(prs)
    add_header(s, prs, "役割分担")
    add_simple_table(
        s, prs,
        LEFT_MARGIN, Inches(1.4), Inches(12.6), Inches(1.9),
        headers=["担当", "タスク"],
        rows=[
            ["龍田 瑠唯", "候補② 凹地黒塗り + GSI 建物データの赤塗り"],
            ["田中さん",  "候補③ SAM3 領域塗り分け"],
        ],
        header_size=18, body_size=16,
        col_widths=[2.5, 9.0],
    )
    add_page_number(s, prs, next_page())

    # ---- Slide 17: 実験条件 (旧 19p、不変 / 可変で 2 列分割) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "実験条件 (前回と同じもの / 今回変更したもの)")

    # 左列: 不変 (前回と同じもの)
    left_w = Inches(6.45)
    right_w = Inches(6.45)
    col_top = Inches(0.85)
    col_h = Inches(5.45)
    gap = Inches(0.05)

    # 左列ヘッダー帯
    lh = s.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        LEFT_MARGIN, col_top, left_w, Inches(0.45),
    )
    lh.fill.solid()
    lh.fill.fore_color.rgb = HEADER_BG
    lh.line.fill.background()
    lp = lh.text_frame.paragraphs[0]
    lp.alignment = PP_ALIGN.CENTER
    lr = lp.add_run()
    lr.text = "不変 (前回と同じもの)"
    set_run(lr, 16, bold=True, color=BLACK)

    # 右列ヘッダー帯
    right_left = LEFT_MARGIN + left_w + gap
    rh = s.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        right_left, col_top, right_w, Inches(0.45),
    )
    rh.fill.solid()
    rh.fill.fore_color.rgb = RGBColor(0xFF, 0xE5, 0xB4)
    rh.line.fill.background()
    rp = rh.text_frame.paragraphs[0]
    rp.alignment = PP_ALIGN.CENTER
    rr = rp.add_run()
    rr.text = "可変 (今回変更したもの)"
    set_run(rr, 16, bold=True, color=BLACK)

    # 左列 本文 (不変: 5/13 第2回ゼミと同じもの) — 14 項目 → 10 項目に圧縮
    add_body(s, prs, [
        ("標高データ源: GSI 5m メッシュ標高データ (dem5a_png z15)", 1),
        ("凹地検出: Wang & Liu 2006 (SAGA = QGIS と同じ充填計算エンジン)", 1),
        ("対象 3 地域: 日立市久慈町 / 酒田市高砂 / 霧島市隼人町", 1),
        ("解析範囲: 4.4 × 3.6 km", 1),
        ("1 ピクセルあたりの深さの下限 = 0.05 m", 1),
        ("凹地の最小面積 = 1,000 m² (≒ 32×32 m)", 1),
        ("凹地の最深部の下限 ≥ 0.50 m", 1),
        ("凹地の底の標高の上限 ≤ 10 m", 1),
        ("建物 1 棟以上含む", 1),
        ("使用ライブラリ: Python / numpy / matplotlib / rasterio / geopandas / shapely / pyproj", 1),
    ], top=col_top + Inches(0.50), left=LEFT_MARGIN, width=left_w,
       height=col_h - Inches(0.50),
       size=14, indent_step=0, line_spacing=1.20, space_after=3)

    # 右列 本文 (可変: 今回 6/24 で変更したもの) — 7 項目 → 5 項目に圧縮
    add_body(s, prs, [
        ("建物データ源: 世界共有の地図データ (OSM) → GSI 公式の建物ベクタデータ", 1),
        ("建物の分類絞り (新規): 普通建物 + 堅ろう建物 のみ採用 (無壁舎は除外)", 1),
        ("凹地内建物の判定: 標高画像から建物中の深さを探す → 凹地と建物の重なり判定 (shapely)", 1),
        ("画像端カット (新規): 凹地が画像の表示範囲に完全に内側に入るもののみ採用", 1),
        ("凹地 ID 番号順: 深さ降順 (1=最深) → 面積昇順 (1=最小)", 1),
    ], top=col_top + Inches(0.50), left=right_left, width=right_w,
       height=col_h - Inches(0.50),
       size=14, indent_step=0, line_spacing=1.20, space_after=3)

    # 末尾: GitHub リンク (クリッカブル)
    gh_url = "https://github.com/rui1313131/flood-risk-detector"
    gh_box = s.shapes.add_textbox(
        LEFT_MARGIN, Inches(6.55),
        prs.slide_width - LEFT_MARGIN - RIGHT_MARGIN, Inches(0.45),
    )
    gh_tf = gh_box.text_frame
    gh_tf.word_wrap = True
    gh_p = gh_tf.paragraphs[0]
    gh_p.alignment = PP_ALIGN.LEFT
    gh_label = gh_p.add_run()
    gh_label.text = "公開コード: "
    set_run(gh_label, 14, bold=True, color=BLACK)
    gh_link = gh_p.add_run()
    gh_link.text = gh_url
    set_run(gh_link, 14, bold=False, color=LINK_BLUE)
    gh_link.hyperlink.address = gh_url

    add_page_number(s, prs, next_page())

    # ---- Slide 20: 進捗状況 ----
    s = add_blank_slide(prs)
    add_header(s, prs, "進捗状況 (2026-06-24 時点)")
    add_simple_table(
        s, prs,
        LEFT_MARGIN, Inches(1.4), Inches(12.6), Inches(2.3),
        headers=["候補", "進捗"],
        rows=[
            ["候補② AND マスク", "実施済 (3 地域の細かい地図範囲、画像端カット適用、表1 の通り)"],
            ["候補③ SAM3 領域塗り分け", "田中さんに依頼 (2026-06-23)"],
        ],
        header_size=16, body_size=14,
        col_widths=[3.0, 7.0],
        label="表2: 候補別の進捗 (2026-06-24 時点)",
    )
    add_page_number(s, prs, next_page())

    # ---- Slide 21: 全体ロードマップ — 現在位置 (0527 slide36 形式) ----
    s = add_blank_slide(prs)
    add_header(s, prs, "全体ロードマップ — 現在位置")

    BADGE_W = Inches(1.005)
    BADGE_H = Inches(0.42)
    BADGE_LEFT = Inches(0.5)
    NAME_LEFT  = Inches(1.798)
    NAME_W     = Inches(1.40)
    DESC_LEFT  = Inches(3.297)
    DESC_W     = Inches(9.69)
    GREEN  = RGBColor(0x4C, 0xAF, 0x50)
    ORANGE = RGBColor(0xFF, 0xA5, 0x00)
    BLUE   = RGBColor(0x4B, 0x8B, 0xBE)
    PURPLE = RGBColor(0x8E, 0x44, 0xAD)

    def add_status_badge(top, color, label):
        sh = s.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            BADGE_LEFT, top, BADGE_W, BADGE_H,
        )
        sh.fill.solid()
        sh.fill.fore_color.rgb = color
        sh.line.fill.background()
        tf = sh.text_frame
        tf.margin_top = Inches(0.02)
        tf.margin_bottom = Inches(0.02)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = label
        set_run(r, 11, bold=True, color=WHITE)

    def add_stage_name(top, name):
        box = s.shapes.add_textbox(NAME_LEFT, top + Inches(0.05),
                                   NAME_W, Inches(0.4))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = name
        set_run(r, 14, bold=True, color=BLACK)

    def add_stage_desc(top, lines, line_h_in=0.32):
        h = Inches(max(0.4, line_h_in * len(lines)))
        box = s.shapes.add_textbox(DESC_LEFT, top + Inches(0.05),
                                   DESC_W, h)
        tf = box.text_frame
        tf.word_wrap = True
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = line
            set_run(r, 13, bold=False, color=BLACK)
            p.space_after = Pt(1)

    rows_spec = [
        (1.00, GREEN,  "完了",   "前回まで", [
            "画像を読める AI (Gemma 4 31B) による四角枠検出 + 入力画像改良 + 指示文 4 パターン比較",
        ]),
        (1.65, GREEN,  "完了",   "今回 = 選択肢① アルゴリズム改良", [
            "・住宅内検出の厳密化 (一部でも触れる判定)",
            "・建物データを GSI 公式の建物ベクタデータ (試験提供 experimental_bvmap) に切替 (OSM 比 約 5.77 倍)",
            "・画像端カット (完全に内側のみ採用) / 凹地 ID 番号を面積昇順に変更",
            "・建物の分類で「普通建物」+「堅ろう建物」のみに絞り",
        ]),
        (3.30, ORANGE, "選択肢", "次回 ②", [
            "AI 側の改良 (指示文改善 / 同地域お手本 / 追加学習)",
            "うち SAM3 部分は田中さんに依頼",
        ]),
        (4.30, BLUE,   "中期目標", "中期", [
            "鹿児島県全域走査 → 危険度ランキング化 → 自治体向けレポート出力",
        ]),
        (4.95, PURPLE, "最終目標", "最終", [
            "全国規模で堰き止め地形候補を自動抽出し、危険度順に列挙",
        ]),
    ]
    for top_in, color, label, name, descs in rows_spec:
        top = Inches(top_in)
        add_status_badge(top, color, label)
        add_stage_name(top, name)
        add_stage_desc(top, descs)

    bottom_box = s.shapes.add_textbox(
        Inches(0.4), Inches(5.85),
        Inches(12.5), Inches(1.3),
    )
    tf = bottom_box.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.LEFT
    p1.space_after = Pt(2)
    r1 = p1.add_run()
    r1.text = "● 今ここ: 選択肢① アルゴリズム改良まで完了 → 次回は選択肢② AI 改良へ"
    set_run(r1, 24, bold=True, color=BLACK)
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.LEFT
    p2.level = 1
    r2 = p2.add_run()
    r2.text = "・最終目標: 全国規模で堰き止め地形候補を網羅し、危険度の高い物から自動で列挙する"
    set_run(r2, 22, bold=False, color=BLACK)

    add_page_number(s, prs, next_page())

    # ---- 保存 ----
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"saved: {OUT_PATH}")
    print(f"slides: {len(prs.slides)}")
    print(f"size  : {OUT_PATH.stat().st_size:,} bytes")


if __name__ == "__main__":
    build()
