"""比較フォルダを再構成:
社長指示「比較とは1枚の画像に複数の画像を載せるのではない」
→ 5/13 と 6/24 の画像を別ファイルとして同フォルダに置く、横並び合成画像は作らない。
地域ごとにサブフォルダ分け。
"""
from pathlib import Path
import shutil

OUT = Path("/mnt/c/Users/msi/Downloads/compare_0513_vs_0624")
# 既存の合成画像と過去の出力を一旦削除
for old in OUT.glob("compare_*.png"):
    old.unlink()
    print(f"  削除: {old.name}")
for old in OUT.glob("0513_*"):
    old.unlink()
    print(f"  削除: {old.name}")
for old in OUT.glob("0624_v2_*"):
    old.unlink()
    print(f"  削除: {old.name}")

src_0513_dir = Path("/mnt/c/Users/msi/Downloads/0513_images")
src_today_root = Path("/home/msi/flood_risk_detector/prefetch")

SITES = [
    ("hitachi_kuji",    "茨城県日立市久慈町",   "image4.png",  "detected_zoom_01_hitachi.png"),
    ("sakata_takasago", "山形県酒田市高砂",     "image7.png",  "detected_zoom_02_sakata.png"),
    ("kirishima_hayato","鹿児島県霧島市隼人町", "image10.png", "detected_zoom_03_kirishima.png"),
]

for slug, label, img_pptx, fname_0513 in SITES:
    site_out = OUT / slug
    site_out.mkdir(parents=True, exist_ok=True)
    # 5/13 元画像
    v1_src = src_0513_dir / img_pptx
    if v1_src.exists():
        shutil.copy2(v1_src, site_out / f"0513_{fname_0513}")
    # 今回 zoom版（同じbbox）
    z = src_today_root / f"{slug}_zoom"
    for name in ("map_overlay_with_sinks.png", "basemap_only.png",
                 "elevation_gsi_classic.png", "map_and_mask.png",
                 "report.txt", "target_sinks.geojson"):
        p = z / name
        if p.exists():
            shutil.copy2(p, site_out / f"0624_{name}")
    print(f"  ✓ {site_out}")

print(f"\n完了 → {OUT}")
for sub in sorted(OUT.iterdir()):
    if sub.is_dir():
        print(f"\n[{sub.name}]")
        for f in sorted(sub.iterdir()):
            print(f"  {f.stat().st_size:>10,} bytes  {f.name}")
