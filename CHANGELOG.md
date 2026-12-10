# Change log

## Unreleased

* Parameters can be put in collapsible sections of the viewer's panel with `Param(group="...")`; sections remember being collapsed when the sketch reloads, and their headers show how many parameters are locked. An "Unlock all" button at the top of the panel unlocks every parameter at once
* LIKE! also writes the parameters to a `.json` config next to the SVG. The Configs box has a "Load file..." button that loads a config or any vsketch SVG, restoring the parameters embedded in it
* Fixed float parameters with a step finer than their value's precision showing too few decimals (e.g. `step=0.05` at 1.25 showed 1.3 and wrote the rounded value back)
* Temperature-controlled randomization: a Temperature setting next to the seed decides how much Randomize (or any new seed) changes the parameters. Each parameter changes with probability equal to the temperature, moving that fraction of the way from the value set by hand toward a sample of its distribution. Distributions default to a bounded number's whole range, all of a choice's options, or 50/50 for booleans, and are set per parameter with `Param(random=...)`: `False`, `vsketch.Range(lo, hi, log=...)`, a list of options, or `vsketch.Custom(fn)`. Per-parameter lock toggles keep parameters out; Keep makes the current values the new starting point. `vsk save --temperature` does the same from the command line
* Each parameter in the viewer has a reset button that restores its declared default (greyed out while the parameter is at its default)
* Added `description` to `Param`: shown as a tooltip when hovering over the parameter's name or input in the viewer (blank lines start paragraphs, newlines break lines, a short `label:` at the start of a line is bold)
* String params whose value is a `#rrggbb` color get a color picker in the viewer, which updates the sketch live as you pick
* The viewer runs one redraw at a time and coalesces param changes made meanwhile into a single follow-up redraw. Fast changes (dragging a color picker, clicking spin boxes) no longer pile up redraws or leave a stale drawing showing
* Fixed the viewer sometimes showing a stale drawing when params change quickly: an older redraw finishing after a newer one no longer replaces it


## 1.2.0 (2025-08-06)

* Added optional `post_finalize()` function to `SketchClass`, to allow sketches to operate on the output SVG (thanks @gatesphere) (#432)
* Update for Python 3.13, drop support for Python 3.10 (#504)
* Update `pyproject.toml` to the standard format (#504)
* Bumped *vpype* to 1.15


## 1.1.0 (2024-01-10)

* Added support for Python 3.12, removed support for Python 3.9 (#418)
* Properly display and export the pen widths set by the sketch (#419)
* Bumped *vpype* to 1.14 (52cdda90a1e04ac39989676ecc37e92a69dd8f25)


## 1.0.0 (2023-07-29)

* Initial release, at last!
