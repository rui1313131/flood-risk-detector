"""v1 (旧版: 凹地全体黒塗り+色別標高 overlay) と v2 (新版: 凹地全体黒塗り+
建物赤可視化+標準地図のみ) を左右に並べた比較画像を 4 地域分作る。"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

# CJK font selection (analyze_sites.py と同じ方式)
for _cand in ("Noto Sans CJK JP", "Noto Sans CJK HK", "Noto Sans CJK SC",
              "IPAexGothic", "TakaoGothic"):
    if any(f.name == _cand for f in fm.fontManager.ttflist):
        plt.rcParams["font.family"] = _cand
        break
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path("/home/msi/flood_risk_detector/prefetch")
SITES = [
    ("hitachi_kuji",      "茨城県日立市久慈町"),
    ("sakata_takasago",   "山形県酒田市高砂"),
    ("kirishima_hayato",  "鹿児島県霧島市隼人町"),
    ("kagoshima_wide",    "鹿児島県広域（桜島）"),
]

for slug, label in SITES:
    site = ROOT / slug
    v1 = site / "map_overlay_with_sinks_v1.png"
    if slug == "kagoshima_wide":
        v2 = site / "map_overlay_with_sinks_no_elev_cap_v2.png"
    else:
        v2 = site / "map_overlay_with_sinks.png"

    if not v1.exists() or not v2.exists():
        print(f"skip {slug}: v1={v1.exists()} v2={v2.exists()}")
        continue

    fig, axes = plt.subplots(1, 2, figsize=(20, 11), dpi=120)
    for ax, p, t in [
        (axes[0], v1, "v1: 旧版（凹地全体黒塗り + 色別標高 overlay + 凡例）"),
        (axes[1], v2, "v2: 新版（凹地全体黒塗り + 建物=赤 + 標準地図のみ）"),
    ]:
        img = mpimg.imread(str(p))
        ax.imshow(img)
        ax.set_title(t, fontsize=11)
        ax.axis("off")
    fig.suptitle(f"{slug} — {label}  /  v1 vs v2 比較", fontsize=14)
    fig.tight_layout()
    out = site / "compare_v1_v2.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {out}")

print("\n完了")
