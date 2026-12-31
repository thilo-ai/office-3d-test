#!/bin/sh
# Makes the small copies of the pictures and of the film for the page. Needs ffmpeg and pdftoppm (poppler).
# Usage: media.sh [film.mp4]. Without a film only the pictures are made.
set -e
film="${1:+$(cd "$(dirname "$1")" && pwd)/$(basename "$1")}"
cd "$(dirname "$0")/.."
mkdir -p src/pictures src/walk
for f in ../pictures/*.jpg; do
  n="$(basename "$f" .jpg)"
  for w in 800 1600; do
    ffmpeg -v error -y -i "$f" -vf "scale=$w:-2:flags=lanczos" -q:v 4 -map_metadata -1 "src/pictures/$n-$w.jpg"
  done
done
pdftoppm -r 110 -f 1 -l 1 -png ../drawings/office.pdf src/pictures/plan
mv src/pictures/plan-*.png src/pictures/plan.png
if [ -n "$film" ]; then
  x264="-an -c:v libx264 -preset slow -crf 25 -pix_fmt yuv420p -movflags +faststart -map_metadata -1"
  ffmpeg -v error -y -i "$film" $x264 src/walk/walk-1080.mp4
  ffmpeg -v error -y -i "$film" -vf scale=960:-2 $x264 src/walk/walk-540.mp4
  ffmpeg -v error -y -ss 5.4 -i "$film" -frames:v 1 -vf scale=1600:-2 -q:v 5 -map_metadata -1 src/walk/still.jpg
fi
