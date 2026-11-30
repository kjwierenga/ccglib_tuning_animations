# ccglib_animations

This repository has animations of the tuning results for the GEMM (matrix multiplication) kernel of `ccglib`. The animations use [Manim](https://www.manim.community/). They show the results for an NVIDIA RTX A4000 GPU.

## The animations

There are four scenes. Each scene is in its own file.

| File | Scene | What it shows |
|---|---|---|
| `scene1_search_space.py` | `SearchSpace` | The search space of the seven tuning parameters. Each point gets a colour for the best TFLOPS that it reached. The scene then shows the best configuration. |
| `scene2_kernel_anatomy.py` | `KernelAnatomy` | What the tuning parameters do. The kernel divides the output matrix into blocks, warps and tensor-core fragments. |
| `scene3_landscape.py` | `Landscape` | The best TFLOPS for each block shape (`M_PER_BLOCK`, `N_PER_BLOCK`). The scene changes K to show how the best block shape moves. |
| `scene4_pareto.py` | `Pareto` | Speed (TFLOPS) against energy efficiency (TFLOPS/J) for each configuration. The Pareto front shows the configurations that no other configuration is better than on both axes. |

The file `common.py` has the shared code. It loads the data, sets the colours and the speed, and has the drawing functions.

## Requirements

- [uv](https://docs.astral.sh/uv/).
- `ffmpeg`. The script `render.sh` uses it.
- The `ccglib_tuning` repository. Put it in the same parent directory as this repository.
- [Node.js](https://nodejs.org/), with `npm`. You need it only to publish the website. Most installations of Node.js include `npm`.

You do not need LaTeX. All the text in the scenes is plain text.

Install the Python packages with this command:

```
uv sync
```

This command makes a `.venv` directory and installs the packages that `pyproject.toml` lists.

## The data

The scenes read the tuning results from this file:

```
../ccglib_tuning/cache/nvidia_rtx_a4000_wmma_complex_gemm_opt_float16_to_float32.parquet
```

If `ccglib_tuning` is in a different location, set the environment variable `CCGLIB_TUNING_DIR`. For example:

```
export CCGLIB_TUNING_DIR=~/src/ccglib_tuning
```

Most scenes show one problem size: batch 1024, M = 256, N = 256 and K = 2048. To change the problem size, change `PROBLEM` in `common.py`.

## Render one scene

To make a quick preview of one scene, use low quality (`-ql`):

```
uv run manim -ql scene1_search_space.py SearchSpace
```

Manim writes the video to `media/videos/<file name>/<quality>/<scene>.mp4`. Use `-qh` for 1080p.

To change the speed of all the scenes, change `PACE` in `common.py`. A value of 1.0 is the original speed. A larger value makes the scenes slower.

## Make the website

The script `render.sh` renders all four scenes at 1080p and 30 frames per second. Then it puts the videos into the `site/` directory:

```
./render.sh
```

To use the videos that you already rendered, add `--no-render`:

```
./render.sh --no-render
```

For each scene, the script does these steps:

1. It renders the scene with Manim (if you did not use `--no-render`).
2. It copies the video to `site/videos/`. It moves the index of the MP4 file to the start of the file (`+faststart`). Thus, a browser can start to play the video before it downloads all of the file.
3. It takes a frame near the end of the video and saves it as a poster image. The browser shows this image before the video plays.

The page `site/index.html` shows the four videos in sequence, with a short description for each video.

To see the website on your computer, do these steps:

```
cd site
python -m http.server
```

Then open http://localhost:8000 in a browser.

## Publish the website

The directory `site/` is a static website. You can put it on any static web host, for example Netlify, Cloudflare Pages or GitHub Pages.

The page has the tag `noindex`. Thus, search engines do not show the page. But anyone who has the URL can see the page. If the videos must stay private, use a host that has password protection or access control.

Git does not track `media/` and `site/videos/`. Thus, a host that builds the website from this repository does not get the videos. Upload the `site/` directory from your computer instead.

### Publish on Netlify

This repository uses the Netlify command-line tool (`netlify-cli`) to upload the website. The file `package.json` sets the version of the tool. The file `package-lock.json` keeps the exact version and a checksum of each package. Thus, each installation gets the same files.

1. Install the tool. Use `npm ci`, not `npm install`. The command `npm ci` installs only the versions in `package-lock.json`:

   ```
   npm ci
   ```

2. Log in to Netlify. Do this step one time on each computer. The command opens a browser window. Give the tool access to your Netlify account:

   ```
   npm run login
   ```

3. Make the website with `./render.sh` (see [Make the website](#make-the-website)).

4. Upload the website:

   ```
   npm run deploy
   ```

   The first time, the tool asks for a Netlify project. Select an existing project, or make a new project. The tool keeps this link in the `.netlify/` directory. Git does not track this directory.

To use a newer version of `netlify-cli`, change the version in `package.json`. Then run `npm install` and commit the two files.

## How the animations were made

We made the animations with [Claude Code](https://claude.com/claude-code) (version 2.1.332, model Claude Sonnet 5.5) on 27 and 28 November 2026. Claude Code wrote the Manim code. It also rendered the scenes and examined frames to find layout problems. A person gave the prompts and examined the videos.

Claude Code worked in the `ccglib_tuning` repository. It examined the code and the tuning data in that repository. The animations are based on this code and data.

These are the prompts, in sequence. The text is the same as the original text.

1. Examine the data:

   > check whats in the parquet file

2. Ask for the animation:

   > create a 3b1b animation showing the tuning parameter space, grill-me if you need  more info to create a good animation

   Claude Code then asked four questions. The first question was about the story of the animation. It gave four options: "Search-space journey", "Kernel anatomy", "Performance landscape" and "Energy vs speed tradeoff". The answer was:

   > create all 4 of these animations

   There was no answer to the other three questions (the data, the length of the video and the Manim dependency). Thus, Claude Code used its recommended options: one problem size, short 1080p videos, and `uv run --with manim`. One scene (`Landscape`) also shows a sweep over K.

3. Make the videos slower:

   > nice videos, but they look a little fast and therefor harder to follow, is this the recommended speed?

   > what do you recommend?

   Claude Code recommended two changes. The first change was one speed factor (`PACE` in `common.py`) for all the scenes. The second change was longer pauses after each new idea, so that the viewer has time to read the text. The answer was:

   > yes do both 1 and 2

4. Correct the layout:

   > on slide 3 of the first scene the tflop scale (0-66) overlaps with the text (only 461...), move all text blocks in the right column further to the right and a bit down to ensure it doesn't overlap with scale

   > In scene 3 at the end the M_PER_BLOCK axis is sometime not obscured when it should, fix that. Also the M_PER_BLOCK text is obscured, move it to the left a bit.

After these prompts, other sessions added `render.sh`, the website in `site/`, `pyproject.toml` and this README. These changes did not change the animations.
