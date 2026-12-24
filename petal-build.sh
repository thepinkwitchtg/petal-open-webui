#!/bin/bash
# petal-build — rebuild OWUI frontend and re-seat the editable install 🌸
#   ./petal-build.sh          full build (svelte + the skin synced + editable re-seat)
#   ./petal-build.sh --skin   css + face fast lane, no npm, ~instant
#
# A-VIBES-b (dec 24): a full build syncs the skin into backend static too (her rig served look.css and the fonts as
# 404, tokens v0.3, until --skin) · the editable install is re-seated with uv (her OWUI venv has no pip): a missing uv
# never stops the build, it says so
#   env (tests and other rigs): PETAL_BUILD_ROOT (the fork) · PETAL_OWUI_PY (the OWUI venv's python) · PETAL_AMBER_PY
set -e
cd "${PETAL_BUILD_ROOT:-$HOME/Gardens/petal-open-webui}"

SRC="static/static"
BUILD="build/static"
BACK="backend/open_webui/static"
OWUI_PY="${PETAL_OWUI_PY:-$HOME/.venvs/openwebui/bin/python}"
AMBER="${PETAL_AMBER_PY:-$HOME/Gardens/Transformation Sequences - Automation/petal_core/petal-amber/petal-amber.py}"

# 🌸 the face — anything in this list gets carried with the skin.
FACE=(favicon.png favicon.ico favicon.svg favicon-96x96.png \
      logo.png splash.png splash-dark.png)

# 🌸 the skin + face, into BOTH build/ and backend static, because config.py wipes every top-level file in backend
#    static on boot and repopulates it from build/ — so build/ has to be truth or a restart eats the tweak.
sync_skin() {
	for dest in "$BUILD" "$BACK"; do
		mkdir -p "$dest/petal"
		cp -r "$SRC/petal/." "$dest/petal/"
		cp "$SRC/custom.css" "$dest/custom.css"
		cp "$SRC/loader.js" "$dest/loader.js"

		for f in "${FACE[@]}"; do
			[[ -f "$SRC/$f" ]] && cp "$SRC/$f" "$dest/$f"
		done
	done

	# 🌸 sveltekit's own root-level favicon — separate lineage, same face
	[[ -f "$SRC/favicon.png" ]] && cp "$SRC/favicon.png" static/favicon.png
	[[ -f "$SRC/favicon.png" ]] && cp "$SRC/favicon.png" build/favicon.png
	return 0
}

if [[ "$1" == "--skin" ]]; then
	# 🌸 skin-only sync.
	if [[ ! -d "$BUILD" ]]; then
		echo "💔 no build/ yet — run a full ./petal-build.sh first"
		exit 1
	fi
	sync_skin
	echo "🌸 skin + face synced — hard-refresh Brave (ctrl+shift+r) 💅"
	exit 0
fi

python3 "$AMBER" snapshot --kind prebuild \
	|| { echo "🥀 amber snapshot failed — not building"; exit 1; }

echo "🌸 building frontend..."
NODE_OPTIONS="--max-old-space-size=8192" npm run build

# 🌸 pyodide-lock.json is refreshed by every build (new package versions from the internet).
#    keep the committed copy so it never shows as a change; the build output keeps the fresh one.
git checkout HEAD -- static/pyodide/pyodide-lock.json 2>/dev/null || true

# 🌸 the skin, into backend static as well (a full build never leaves it behind)
sync_skin
echo "🌸 skin + face synced into build/ and backend static"

# 🌸 the editable install, re-seated with uv (her OWUI venv has no pip) · never stops the build
echo "🌸 re-seating editable install..."
if ! command -v uv >/dev/null 2>&1; then
	echo "⚠️  uv not found — the editable install wasn't re-seated (the build itself is done)."
	echo "   once uv is here: uv pip install --python \"$OWUI_PY\" -e ."
elif [[ ! -x "$OWUI_PY" ]]; then
	echo "⚠️  no OWUI python at $OWUI_PY — the editable install wasn't re-seated (set PETAL_OWUI_PY; the build itself is done)"
elif ! uv pip install --python "$OWUI_PY" -e . --quiet; then
	echo "⚠️  uv couldn't re-seat the editable install — the build itself is done"
fi

# 🌸 hush graft — merges can eat the block in routers/tasks.py; this puts it back.
#    swaps between markers, rolls itself back if it no longer fits upstream,
#    and never stops the build (without it, hush just whispers from the pool).
# retired nov 27: hush lives in git now (A47+); the graft pasted an older block over it
# bash ./petal-hush-apply.sh || echo "⚠️  hush graft skipped — build continues, live whispers off until fixed"

echo "✨ done~ restart open-webui serve to pick up changes"

# 🌸 self-heal the chroma tombstone ghost — safe in EITHER state:
#   owui up   → reports drift, defers, touches nothing
#   owui down → backs up + nukes in the safe window, your restart brings her back clean
chmod +x ./petal-ghost-check.sh
./petal-ghost-check.sh || echo "⚠️  ghost check skipped — build is done either way"
