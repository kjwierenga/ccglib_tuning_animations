# ccglib_tuning_animations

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
- A clone of the [`ccglib_tuning`](https://github.com/nlesc-wisdom/ccglib_tuning) repository. It has the tuning data (see [The data](#the-data)).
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

This path is correct only if `ccglib_tuning` is in the same parent directory as this repository. If `ccglib_tuning` is in a different directory, set the environment variable `CCGLIB_TUNING_DIR` to that directory. For example:

```
export CCGLIB_TUNING_DIR=~/Projects/github.com/nlesc-wisdom/ccglib_tuning
```

Set this variable before you render a scene or run `render.sh`. To keep the setting, add the line to your shell startup file (for example `~/.bashrc`).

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

The page `site/index.html` shows the four videos in sequence, with a short description for each video. It has a link to a second page, `site/making-of.html`. At the end, `render.sh` runs `build_site.py`, which makes this second page from `MAKING_OF.md`. Git does not track `site/making-of.html`, because `build_site.py` makes it again each time. Both pages use the same stylesheet, `site/style.css`.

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

The file [`MAKING_OF.md`](MAKING_OF.md) explains how the animations were made. It shows the prompts that we gave to Claude Code. The website has the same text on a separate page (`making-of.html`). The script `build_site.py` makes this page from `MAKING_OF.md`. Thus, if you change the text, change only `MAKING_OF.md`.
