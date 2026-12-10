# Change log

## Unreleased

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
