#!/bin/zsh
PROJECT_DIR="/Users/otoyo/Documents/Codex/2026-04-22-python-cli-mp4-mp3-wav-ffmpeg"
cd "$PROJECT_DIR/scripts"
python3 start_loudness_detector.py
echo
read -k 1 "?Press any key to close this window..."
