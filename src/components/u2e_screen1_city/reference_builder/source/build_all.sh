#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 generate_hiddenline_frames.py --start 0 --end 150
python3 generate_hiddenline_frames.py --start 150 --end 300
python3 generate_hiddenline_frames.py --start 300 --end 450
python3 generate_hiddenline_frames.py --start 450 --end 601
python3 combine_chunks.py
python3 quantize_screen1.py
python3 stabilize_screen1_payload.py
python3 build_delta_stream.py
python3 build_rom_delta.py
python3 make_video.py
