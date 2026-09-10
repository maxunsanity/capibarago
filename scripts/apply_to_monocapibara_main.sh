#!/usr/bin/env bash
# 맥미니 본편 monocapibara 에 Hyanga attack_b v6 적용
# 사용: bash scripts/apply_to_monocapibara_main.sh "/Users/max/1_작업 폴더/모노카피바라 프로젝트/monocapibara"

set -euo pipefail
ROOT="${1:?monocapibara 본편 경로를 인자로 넣어 주세요}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -d "$ROOT/data/sprites/hyanga" ]]; then
  echo "ERR: 본편 경로가 아닌 것 같아요: $ROOT"
  exit 1
fi

STAMP=$(date +%Y%m%d_%H%M%S)
BACKUP="$ROOT/backups/backup_${STAMP}_attack_b_v6_apply"
mkdir -p "$BACKUP"

for rel in \
  data/sprites/hyanga/attack_b \
  docs/art/sprites/hyanga/engine/attack_b \
  dist/sprites/hyanga/attack_b
do
  if [[ -d "$ROOT/$rel" ]]; then
    mkdir -p "$BACKUP/$(dirname "$rel")"
    cp -a "$ROOT/$rel" "$BACKUP/$rel"
  fi
  mkdir -p "$ROOT/$(dirname "$rel")"
  rm -rf "$ROOT/$rel"
  cp -a "$SRC/$rel" "$ROOT/$rel"
  echo "OK $rel"
done

echo ""
echo "적용 완료: attack_b_v6_alpha_harden_v2_2026-09-10"
echo "백업: $BACKUP"
echo "전투연출툴: dist/sprites/hyanga/attack_b/ 반영됨 → 툴 새로고침"
