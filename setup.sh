#!/usr/bin/env bash
# Menyiapkan alat untuk sistem konten Kayumanis (aman dijalankan berulang kali).
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { apt-get update -qq && apt-get install -y -qq ffmpeg; }
python3 -c "import numpy, scipy, PIL" 2>/dev/null || pip install -q numpy scipy pillow
for t in calm groove warm noir lounge; do
  [ -f "aset/musik/kayumanis_$t.m4a" ] || python3 buat_musik.py "$t"
done
ls aset/font/*.ttf >/dev/null && ls aset/logo.png >/dev/null
mkdir -p masuk hasil
echo "Siap: ffmpeg, musik, font, logo OK."
