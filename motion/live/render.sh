#!/usr/bin/env bash
# Source: the completed 30 fps vertical edit, with its original game and mix.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
if [[ $# != 2 || ! -f "$1" || -e "$2" ]]; then
    echo 'Usage: bash motion/live/render.sh Thap_dung_nham_MC_that.mp4 new.mp4' >&2
    exit 2
fi
source_file=$(realpath "$1")
output=$(realpath -m "$2")
plate="$root/anh-mc/09-cong-chua-xanh-troi.png"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
info=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames -of csv=p=0 "$source_file")
case "$info" in
  512,910,30/1,708) split=324 ;;
  1080,1920,30/1,708) split=688 ;;
  *) echo "Expected the Tháp dung nham edit (512x910 or 1080x1920, 708 frames, 30fps), got $info" >&2; exit 2 ;;
esac
node "$here/performance.mjs" > "$tmp/cues"
[[ $(wc -l < "$tmp/cues") == 708 ]]
g++ -O3 -std=c++17 -fopenmp -Wall -Wextra "$here/streamer.cpp" -o "$tmp/live"
ffmpeg -v error -i "$plate" -vf 'crop=1024:652:0:0' -frames:v 1 -pix_fmt rgb24 -f rawvideo "$tmp/plate"
ffmpeg -v error -i "$source_file" -vf "scale=1024:1820:flags=lanczos,crop=448:112:0:0" -frames:v 1 -pix_fmt rgb24 -f rawvideo "$tmp/name"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
"$tmp/live" "$tmp/plate" "$tmp/name" "$tmp/cues" |
  ffmpeg -nostdin -v error -n -f rawvideo -s 1024x652 -pix_fmt rgb24 -framerate 30 -i pipe:0 -i "$source_file" \
    -filter_complex_threads 2 -filter_complex \
    "[0:v]scale=1080:688:flags=lanczos:out_color_matrix=bt709,format=yuv420p,setsar=1[mc];[1:v:0]crop=iw:ih-${split}:0:${split},scale=1080:1232:flags=lanczos,setsar=1[g];[mc][g]vstack=shortest=1[v]" \
    -map '[v]' -map 1:a:0 -c:v libx264 -threads 5 -preset veryfast -crf 16 \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 -pix_fmt yuv420p \
    -c:a copy -movflags +faststart "$tmp/live.mp4"
count=$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$tmp/live.mp4")
[[ $count == 708 ]] || { echo "Unexpected frame count: $count" >&2; exit 1; }
for pair in source result; do
    file=$source_file
    if [[ $pair == result ]]; then file="$tmp/live.mp4"; fi
    ffmpeg -v error -i "$file" -map 0:a:0 -c:a copy -f hash -hash sha256 - > "$tmp/$pair.hash"
done
cmp "$tmp/source.hash" "$tmp/result.hash"
mv -n "$tmp/live.mp4" "$output"
[[ ! -e "$tmp/live.mp4" ]]
echo "OK: $count frames. Original audio packets preserved. $output"
