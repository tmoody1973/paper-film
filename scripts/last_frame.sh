#!/usr/bin/env bash
# scripts/last_frame.sh <clip.mp4> <out.png> : grab the final frame for start_image chaining
set -euo pipefail
ffmpeg -v error -y -sseof -0.1 -i "$1" -frames:v 1 -update 1 "$2"
