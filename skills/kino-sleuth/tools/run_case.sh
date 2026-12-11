#!/usr/bin/env bash
# Run the machine steps of one case end to end: pose, gate, then/now, light, card.
#
#   tools/run_case.sh <case-dir> <lat,lon> <film-year> [radius] [heading] [spread]
#
# <case-dir> must already contain still/still.json (from still.py) and film.json (from film.py), and may
# contain cues.txt (one "side|weight|text" per line for setgate.py) and notes.md (for the card).
# Every step writes its own files next to those, so a failure is visible in the directory.
set -u
if [ "$#" -lt 3 ]; then
  echo "usage: $0 <case-dir> <lat,lon> <film-year> [radius] [heading] [spread]" >&2
  exit 2
fi
CASE="$1"; AT="$2"; YEAR="$3"; RADIUS="${4:-60}"; HEADING="${5:-}"; SPREAD="${6:-40}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
S="$HERE/scripts"
STILL="$CASE/still/frame.jpg"
PY_BIN="$(command -v python3 || command -v python || echo "uv run python")"

ALIGN=("$S/reframe.py" align "$STILL" --at "$AT" --radius "$RADIUS" --film-year "$YEAR"
       --still-json "$CASE/still/still.json" --out "$CASE/align.json")
[ -n "$HEADING" ] && ALIGN+=(--heading "$HEADING" --spread "$SPREAD")

echo "== pose"; uv run "${ALIGN[@]}" || exit 1

echo "== gate"
CUE_ARGS=()
if [ -f "$CASE/cues.txt" ]; then
  while IFS='|' read -r side weight text; do
    [ -z "${side:-}" ] && continue
    CUE_ARGS+=(--cue "$text" --cue-side "$side" --cue-weight "$weight")
  done < "$CASE/cues.txt"
fi
ACCESS="$(cat "$CASE/access.txt" 2>/dev/null || echo unknown)"
uv run "$S/setgate.py" --film "$CASE/film.json" --align "$CASE/align.json" "${CUE_ARGS[@]}" --access "$ACCESS" --out "$CASE/setgate.json" || true

echo "== then/now"
uv run "$S/thennow.py" "$STILL" --pose "$CASE/align.json" --film-year "$YEAR" --out "$CASE/thennow.json" || true

echo "== light"
LIGHT=("$S/lightmatch.py" --out "$CASE/light.json")
POSE_OK="$($PY_BIN -c 'import json,sys; b=json.load(open(sys.argv[1])).get("best",{}); print(1 if b.get("inliers",0)>=15 or b.get("semantic_locked") else 0)' "$CASE/align.json" 2>/dev/null || echo 0)"
if [ "$POSE_OK" = "1" ]; then
  LIGHT+=(--pose "$CASE/align.json")
elif [ -f "$CASE/site.json" ]; then
  LIGHT+=(--pose "$CASE/site.json")
else
  LIGHT+=(--at "$AT")
  [ -n "$HEADING" ] && LIGHT+=(--heading "$HEADING")
fi
SUNREL="$(cat "$CASE/sun_rel.txt" 2>/dev/null || echo)"
[ -n "$SUNREL" ] && LIGHT+=(--sun-rel "$SUNREL")
if [ -f "$CASE/tz.txt" ]; then
  TZ_VAL="$(tr -d '[:space:]' < "$CASE/tz.txt")"
  [ -n "$TZ_VAL" ] && LIGHT+=(--tz "$TZ_VAL")
fi
uv run "${LIGHT[@]}" || true

echo "== card"
CARD=("$S/card.py" --film "$CASE/film.json" --still "$CASE/still/still.json" --pose "$CASE/align.json"
      --light "$CASE/light.json" --setgate "$CASE/setgate.json" --out "$CASE/card.png")
[ -f "$CASE/site.json" ] && CARD+=(--site "$CASE/site.json")
if [ -f "$CASE/thennow.json" ] && $PY_BIN -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if not d.get("error") else 1)' "$CASE/thennow.json" 2>/dev/null; then
  CARD+=(--thennow "$CASE/thennow.json")
fi
[ -f "$CASE/notes.md" ] && CARD+=(--notes "$CASE/notes.md")
[ -f "$CASE/scene.txt" ] && CARD+=(--scene "$(cat "$CASE/scene.txt")")
uv run "${CARD[@]}" || true
echo "== done: $CASE"
