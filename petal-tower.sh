#!/usr/bin/env bash
# 🗼 petal tower — what her pictures cost each reply, and whether vLLM's vision tower reads each one once (slice A58b)
#
#   ./petal-tower.sh                               a 10-turn chat, 3 pictures (832×1216), the four ways
#   ./petal-tower.sh --size 1024x1024 --turns 12   another shape
#   ./petal-tower.sh --via http://127.0.0.1:8010   through the wellspring: does each picture's name reach vLLM?
#   ./petal-tower.sh --json                        every number, for a thread
#
# the chat and its pictures are made here (nothing of hers is read); numbers only. vLLM must be running (VLLM_URL,
# default http://127.0.0.1:8000). its kept-token count needs --enable-prompt-tokens-details.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/petal-tower.py" "$@"
