"""5/13 第2回ゼミで使った日立 zoom 版検出結果 (detected_zoom_01_hitachi.png =
image4.png) と、今回の最新 v2 を左右に並べた比較画像を作る。"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

for _cand in ("Noto Sans CJK JP", "Noto Sans CJK HK", "Noto Sans CJK SC",
              "IPAexGothic", "TakaoGothic"):
    if any(f.name == _cand for f in fm.fontManager.ttflist):
        plt.rcParams["font.family"] = _cand
        break
plt.rcParams["axes.unicode_minus"] = False

v1 = Path("/mnt/c/Users/msi/Downloads/0513_images/image4.png")  # detected_zoom_01_hitachi.png
v2 = Path("/home/msi/flood_risk_detector/prefetch/hitachi_kuji_zoom/map_overlay_with_sinks.png")
out = Path("/mnt/c/Users/msi/Downloads/compare_hitachi_0513_vs_today.png")

assert v1.exists(), f"missing v1: {v1}"
assert v2.exists(), f"missing v2: {v2}"

fig, axes = plt.subplots(1, 2, figsize=(20, 11), dpi=120)
for ax, p, t in [
    (axes[0], v1, "5/13 第2回ゼミ発表時 (detected_zoom_01_hitachi.png)\n色別標高 + ヒルシェード + 赤半透明凹地 + 凡例 + 入力点クロスヘア"),
    (axes[1], v2, "2026-06-24 今回 v2 (map_overlay_with_sinks.png)\n標準地図のみ + 凹地=黒塗り + 凹地内の建物=赤 (不透明)"),
]:
    img = mpimg.imread(str(p))
    ax.imshow(img)
    ax.set_title(t, fontsize=11)
    ax.axis("off")
fig.suptitle("茨城県日立市久慈町 — 5/13 旧版 vs 6/24 v2 アルゴリズム改善後", fontsize=14)
fig.tight_layout()
fig.savefig(out, bbox_inches="tight")
plt.close(fig)
print(f"✓ {out}  ({out.stat().st_size:,} bytes)")
