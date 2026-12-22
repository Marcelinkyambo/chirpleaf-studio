#!/bin/bash
# fit.sh in.mp4 out.mp4 -> same picture size, HEVC, small enough for the upload link (under 95 MB). Copies files that already fit.
set -e; s=$(stat -c %s "$1"); if [ $s -lt 95000000 ]; then cp "$1" "$2"; exit; fi
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"); k=$(python3 -c "print(int(min(9000, 90e6*8/$d/1000-260)))")
ffmpeg -v error -y -i "$1" -c:v libx265 -preset fast -b:v ${k}k -maxrate $((k*2))k -bufsize $((k*3))k -tag:v hvc1 -pix_fmt yuv420p -x265-params log-level=error -c:a copy -movflags +faststart "$2.tmp.mp4"; mv "$2.tmp.mp4" "$2"; stat -c '%s bytes' "$2"
