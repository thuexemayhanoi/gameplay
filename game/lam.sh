#!/bin/sh
# sh game/lam.sh <tập> <thư mục tạm> <ra.mp4> [ảnh MC]
# Ví dụ: sh game/lam.sh thap-dung-nham ../tam thap.mp4 anh-mc/09-cong-chua-xanh-troi.png
set -eu
cd "$(dirname "$0")/.."
TAP=$1; TAM=$2; RA=$3; ANH=${4:-anh-mc/09-cong-chua-xanh-troi.png}
mkdir -p "$TAM"
[ -d kho/node_modules/three ] || (cd kho && npm install --no-audit --no-fund)
python3 game/am-thanh.py "$TAP" "$TAM/am.wav"
node game/quay.mjs "$TAP" "$TAM/khung" --anh "$ANH"
ffmpeg -v error -y -framerate 30 -i "$TAM/khung/%05d.jpg" -i "$TAM/am.wav" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$RA"
