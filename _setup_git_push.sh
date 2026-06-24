#!/bin/bash
# 2026-06-24 改修分を新ブランチで GitHub に push する準備
# 前回 (main = 5/13 時点コード) と分離するため新ブランチ作成
set -e
cd /home/msi/flood_risk_detector

BRANCH="2026-06-24-gsi-vector-improvements"
REMOTE_URL="https://github.com/rui1313131/flood-risk-detector.git"

echo "=== Step 1: git init ==="
if [ ! -d .git ]; then
    git init -b "$BRANCH"
    git config user.email "ru.tatuta@example.local"
    git config user.name "ru tatuta (kiyaku-mc)"
else
    echo "  (既に .git あり)"
fi

echo
echo "=== Step 2: docs/2026-06-24/ に Windows 資料コピー ==="
mkdir -p docs/2026-06-24
DLS="/mnt/c/Users/msi/Downloads"
for f in "2026年第4回凹み地形ゼミ_発表資料.pptx" \
         "build_pptx_4th_v3.py" \
         "2026年第4回凹み地形ゼミ_スライドアウトライン_v3.md" \
         "2026年第3回凹み地形ゼミ_議事録.md" \
         "今回の実験_作業計画書.md"; do
    if [ -f "$DLS/$f" ]; then
        cp "$DLS/$f" "docs/2026-06-24/$f"
        echo "  ✓ $f"
    fi
done
# 比較フォルダ一式
if [ -d "$DLS/compare_0513_vs_0624" ]; then
    rm -rf "docs/2026-06-24/compare_0513_vs_0624"
    cp -r "$DLS/compare_0513_vs_0624" "docs/2026-06-24/"
    echo "  ✓ compare_0513_vs_0624/"
fi

echo
echo "=== Step 3: remote 追加 + fetch ==="
if ! git remote | grep -q origin; then
    git remote add origin "$REMOTE_URL"
fi
git fetch origin --quiet 2>&1 | head -5

echo
echo "=== Step 4: ブランチ確認 ==="
git branch --show-current

echo
echo "=== Step 5: add + status ==="
git add -A
git status --short | head -40
echo "  合計: $(git status --short | wc -l) ファイル"

echo
echo "=== Step 6: コミット作成 ==="
COMMIT_MSG="GSI ベクタタイル建物 + 画像端カット + 第4回ゼミ資料 (2026-06-24 アルゴリズム改良)

主な変更:
- 建物データ源を OSM (osmnx) から GSI 公式ベクタタイル experimental_bvmap に切替
- ftCode 3101 (普通建物) + 3111 (堅ろう建物) のみ採用、3102/3112 無壁舎は除外
- 凹地内建物判定を shapely intersects (重なり判定) に変更
- 画像端カット (凹地が画像枠に完全包含されているもののみ採用) を追加
- 凹地 ID 番号を面積昇順 (1 = 最小) に変更
- 比較フォルダ docs/2026-06-24/compare_0513_vs_0624/ 同梱
- 第4回ゼミ pptx (20 枚) 同梱

5/13 第2回ゼミ時点の main ブランチとは別ブランチ 2026-06-24-gsi-vector-improvements で管理"

git commit -m "$COMMIT_MSG" || echo "  (変更なし or 既にコミット済み)"

echo
echo "=== Step 7: push 手順 (社長手動) ==="
echo "次のコマンドを社長が実行してください (GitHub PAT 認証が必要):"
echo
echo "  cd /home/msi/flood_risk_detector"
echo "  git push -u origin $BRANCH"
echo
echo "認証で username = GitHub アカウント名、password = Personal Access Token (PAT)"
echo "PAT は https://github.com/settings/tokens で発行 (repo スコープ必須)"
echo
echo "=== 完了 ==="
