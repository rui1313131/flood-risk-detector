"""5/13 第2回ゼミ発表時 vs 2026-06-24 改善版 比較フォルダ作成"""
from pathlib import Path
import shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

for _c in ("Noto Sans CJK JP","IPAexGothic","TakaoGothic"):
    if any(f.name == _c for f in fm.fontManager.ttflist):
        plt.rcParams["font.family"] = _c; break

OUT = Path("/mnt/c/Users/msi/Downloads/compare_0513_vs_0624")
OUT.mkdir(parents=True, exist_ok=True)

# 5/13 image: pptx 内ファイル名は元画像名どおり
SITES = [
    ("hitachi_kuji",    "茨城県日立市久慈町",   "image4.png",  "detected_zoom_01_hitachi.png"),
    ("sakata_takasago", "山形県酒田市高砂",     "image7.png",  "detected_zoom_02_sakata.png"),
    ("kirishima_hayato","鹿児島県霧島市隼人町", "image10.png", "detected_zoom_03_kirishima.png"),
]

src_0513_dir = Path("/mnt/c/Users/msi/Downloads/0513_images")
src_today_root = Path("/home/msi/flood_risk_detector/prefetch")

# 元画像コピー（zoom 版が完成していれば優先、なければメイン版）
for slug, label, img_pptx, fname_0513 in SITES:
    v1_src = src_0513_dir / img_pptx
    v1_dst = OUT / f"0513_{slug}_{fname_0513}"
    if v1_src.exists():
        shutil.copy2(v1_src, v1_dst)
    # 今回 v2: zoom版あれば優先（同じ bbox 範囲のため比較しやすい）
    zoom_path = src_today_root / f"{slug}_zoom" / "map_overlay_with_sinks.png"
    main_path = src_today_root / slug / "map_overlay_with_sinks.png"
    today_src = zoom_path if zoom_path.exists() else main_path
    today_dst = OUT / f"0624_v2_{slug}_{today_src.parent.name}_map_overlay_with_sinks.png"
    if today_src.exists():
        shutil.copy2(today_src, today_dst)

# 比較画像（左右並び）
for slug, label, img_pptx, fname_0513 in SITES:
    v1 = src_0513_dir / img_pptx
    zoom_path = src_today_root / f"{slug}_zoom" / "map_overlay_with_sinks.png"
    main_path = src_today_root / slug / "map_overlay_with_sinks.png"
    v2 = zoom_path if zoom_path.exists() else main_path
    if not (v1.exists() and v2.exists()):
        print(f"skip {slug}: v1={v1.exists()} v2={v2.exists()}")
        continue
    note = "(zoom 同範囲)" if zoom_path.exists() else "(メイン範囲, 5/13 zoom と範囲違いあり)"
    fig, axes = plt.subplots(1, 2, figsize=(20, 11), dpi=120)
    for ax, p, t in [
        (axes[0], v1, f"5/13 第2回ゼミ発表時\n{img_pptx} ({fname_0513})\n色別標高+ヒルシェード+赤半透明凹地+凡例"),
        (axes[1], v2, f"2026-06-24 改善版 {note}\n凹地=黒塗り + 凹地内の建物=赤 (GSI ベクタタイル 建物) + 標準地図のみ"),
    ]:
        img = mpimg.imread(str(p))
        ax.imshow(img)
        ax.set_title(t, fontsize=11)
        ax.axis("off")
    fig.suptitle(f"{slug} — {label}  /  5/13 旧版 vs 6/24 改善版", fontsize=14)
    fig.tight_layout()
    out = OUT / f"compare_{slug}.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {out}")
print(f"\nフォルダ: {OUT}")
