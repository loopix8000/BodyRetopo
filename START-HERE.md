# Body Retopology

[English](README.md) · [한국어](README.ko.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

## Use the skill

1. Install Blender and Python 3.10 or newer with NumPy and Pillow. Set `BLENDER_BIN` to the executable path if Blender is outside the usual search paths.
2. Copy [body-retopology](body-retopology/) into the active skills folder. Back up any previous installation first.
   - Codex uses `$CODEX_HOME/skills` or `~/.codex/skills`.
   - Claude Code uses `$CLAUDE_CONFIG_DIR/skills` or `~/.claude/skills`. Copy [Claude-Code/run.md](Claude-Code/run.md) over `references/run.md` inside the Claude Code installation. Its relative links resolve from there.
3. From the installed skill folder, run `python scripts/retopo.py doctor` to verify Blender, Python dependencies and the embedded QuadLoom files. Run `python scripts/retopo.py refs --list` to list the plates.

The [run guide](body-retopology/references/run.md) covers input preparation, design, editing and review. Use [the PDF](body-retopology/references/anatomy/Body-Retopology-Atlas.pdf) directly on GitHub. For the [interactive atlas](body-retopology/references/anatomy/index.html), open the HTML file locally after downloading the repository.

## Repository contents

- [The skill](body-retopology/) includes the Python runtime, the Blender atlas, 18 plates and the v10 case study. The [source credits](body-retopology/references/anatomy/Sources.md) identify the reference assets.
- [The two design records](examples/v10/) show how the review regions and 54 guide paths were specified. Their coordinates and hashes belong to the original project.
- [The embedded editor](body-retopology/vendor/quadloom/) runs from the files in this repository. Its [MIT license](body-retopology/vendor/quadloom/LICENSE), [upstream revision](body-retopology/vendor/quadloom/ORIGIN.json) and [local changes](docs/quadloom/local.patch) are included. A separate checkout is optional for normal use.

## Development notes

The top-level packaging and installation scripts are for the original development workspace. They expect a local QuadLoom Git checkout at the revision in `ORIGIN.json` with the recorded patch applied. The manual installation above works directly from this repository.

The atlas authoring scripts and full delivery tests use additional source assets, earlier comparison results and local project paths. The downloaded model bundles, the original sculpt, intermediate renders and machine-specific backups stay outside the repository. The [card images and measurements](docs/cards/) and finished atlas are included.
