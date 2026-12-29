#!/bin/bash
# usage: dl.sh name timestamp jobid ...
cd "$(dirname "$0")/raw"
while [ $# -ge 3 ]; do curl -sSf -m 90 -o "$1.png" "https://d8j0ntlcm91z4.cloudfront.net/user_30mEjed6zHiDEekIloEQqveHven/hf_20261229_$2_$3.png" && ffmpeg -v error -y -i "$1.png" -q:v 2 "$1.jpg" && rm "$1.png" && echo "$1"; shift 3; done
