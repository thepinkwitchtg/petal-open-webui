#!/usr/bin/env bash
# 🧭 petal prefix — how much of each turn vLLM could keep, and where her prompt first changed (slice A58)
#
#   ./petal-prefix.sh                 her newest chat
#   ./petal-prefix.sh <chat id>       that chat (its id is in the address bar: /c/<chat id>)
#   ./petal-prefix.sh <chat id> --words   a few of her words around each change, for her eyes only
#
# numbers and source names only (unless --words). OWUI must be running (OWUI_URL, default http://127.0.0.1:3000);
# vLLM's own counters come from VLLM_URL (default http://127.0.0.1:8000). vLLM says per reply how much it reused
# only when it runs with --enable-prompt-tokens-details.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/petal-prefix.py" "$@"
