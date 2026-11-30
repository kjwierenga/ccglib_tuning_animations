#!/usr/bin/env bash
# Render the manim scenes and package them as a static site in site/.
#
#   ./render.sh               render all scenes at 1080p30, then package
#   ./render.sh --no-render   package the renders that already exist
#
# Packaging remuxes each MP4 with +faststart (so browsers can start playback
# before the whole file has downloaded) and extracts a poster frame. It also
# makes site/making-of.html from MAKING_OF.md (see build_site.py).
# Deploy the result with, for example:
#   npx wrangler pages deploy site --project-name ccglib-tuning-animations
set -euo pipefail

cd "$(dirname "$0")"

# module:SceneClass, in the order they appear on the page.
SCENES=(
  scene1_search_space:SearchSpace
  scene2_kernel_anatomy:KernelAnatomy
  scene3_landscape:Landscape
  scene4_pareto:Pareto
)

RENDER=1
[[ "${1:-}" == "--no-render" ]] && RENDER=0

OUT=site/videos
mkdir -p "$OUT"

for entry in "${SCENES[@]}"; do
  module=${entry%%:*}
  scene=${entry##*:}

  if (( RENDER )); then
    echo "==> rendering $scene"
    uv run manim -qh --frame_rate 30 "$module.py" "$scene"
  fi

  src=media/videos/$module/1080p30/$scene.mp4
  if [[ ! -f "$src" ]]; then
    echo "error: $src not found (render it first, without --no-render)" >&2
    exit 1
  fi

  echo "==> packaging $scene"
  ffmpeg -loglevel error -y -i "$src" -c copy -movflags +faststart "$OUT/$scene.mp4"
  ffmpeg -loglevel error -y -sseof -0.5 -i "$src" -frames:v 1 -q:v 3 "$OUT/$scene.jpg"
done

echo "==> building text pages"
uv run build_site.py

echo "==> site ready in $(pwd)/site"
ls -lh "$OUT"
