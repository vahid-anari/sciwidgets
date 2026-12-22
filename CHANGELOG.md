# Changelog

Each version is a Git tag (`vX.Y.Z`) and is on [PyPI](https://pypi.org/project/sciwidgets/).
From 0.10.4 on, pushing a tag also publishes a GitHub Release with that version's notes.

## 0.21.0 — 2026-12-22

- `sciwidgets.devtools`: the figures tool says what it is making, `[ 7/24] tab_ics ... done, 4 s`.
- `sciwidgets.devtools`: `main(SHOTS, GIFS, reset=...)` takes all pictures of an app in one process
  instead of starting it for each. Between pictures it closes what was left open, restores the window
  and calls the app's `reset`; `--fresh` and `Shot(fresh=True)` start the app anew, and a picture that
  fails is tried once more in a fresh process. Without `reset` every item keeps its own process.
- `sciwidgets.devtools`: a script that raises fails at once instead of after three minutes.

## 0.20.0 — 2026-12-21

- The `S` format can write small numbers as ordinary numbers: `plain_from` (on `FloatSlider`,
  `FloatRangeSlider`, `ArraySlider`, `MultiVariableSlider`, in panel descriptions and per slider in
  pulse/step editors; `set_plain_from`; `pretty_sci_text` / `value_to_text(..., plain_from=)`) is the
  lower end of the plain range, whose upper end stays 10^digits. With it the text always has exactly
  the set number of significant digits, trailing zeros included, so it keeps its length while a slider
  moves: with `"{:.3S}"` and `plain_from=0.001`, 0.0005 → 5.00×10⁻⁴, 0.087 → 0.0870, 0.25 → 0.250,
  3 → 3.00, 530 → 530, 1234.5 → 1.23×10³. Without it nothing changes.

## 0.19.0 — 2026-12-16

- Panels: `align="page"` (`ParameterPage`), or `"align": "page"` on a tab or for all tabs in a
  `ParameterTabs` description, gives the widgets of all groups of a page one name width and one value
  width, so sliders in different groups line up. The default, `"column"`, aligns each group on its own
  as before.
- A tab hidden with `ParameterTabs.set_tab_visible(id, False)` no longer counts in the panel's size
  (a tall hidden tab used to leave empty space under every other tab).
- Pulse and step editors that have not been shown yet report the size of what they show: a step
  editor in constant mode was about 140 px too tall (the hidden step formulas still counted), which
  made the tabs around it too tall.

## 0.18.0 — 2026-12-16

- `show_critical`, `show_warning`, `show_information` and `MessageDialog` take `details=`: a long
  plain text (e.g. a traceback) behind a *Details…* button, shown in a scrollable window with *Copy*.
- `InfoDialog.set_html(html)` changes the text of an open dialog and keeps the scroll position, for
  a window that follows the app; `html()` returns the last HTML.
- `axes_style["offset_math"]` (off by default) writes a plot axis' offset as ×10ⁿ instead of `1e-9`,
  for that canvas only.

## 0.17.0 — 2026-12-15
- `MathComboBox` items take the colors Qt gives a combo box's own text (`ButtonText` in the box, `Text` in the list), made opaque: macOS gives text colors 85 % opacity, which made the thin math strokes look grey beside a `MathLabel`.
- Switching light and dark (`set_color_scheme`, and the style sheet applied again after it) no longer crashes now and then: Python's garbage collector is paused while Qt sends every widget the change, so it cannot free a dropped page or dialog in the middle of that walk.

- Line edits whose unit and name are chosen from combo boxes. `ParameterLineEdit(unit_choices=...)`
  shows the unit as a combo box; `label_choices=...` makes the name a combo box too, for a field
  that holds one of several quantities (λ or ν, τ₀ or A), each with its own units and a conversion
  (`to_base` / `from_base`, or `"reciprocal": k` in JSON). The value (`get_value`, `set_value`,
  `valueChanged`, `init_val`) is the number as entered, in the chosen unit and for the chosen name
  (6.7 with `get_unit()` "GHz" and `get_label_choice()` "frequency"), so an app stores what the user
  typed and reopens exactly that. `get_base_value()` / `set_base_value()` give the base quantity in
  the base unit when the app computes; the limits are those of the base value, also through a
  decreasing conversion. Picking another unit or name keeps the quantity and converts the number
  (full precision, float noise rounded away), and picking the old one again restores exactly the
  number that was there. A pick emits `labelChoiceChanged`, `unitChanged`, then `valueChanged`
  (always, last). Also `set_unit`, `set_label_choice`, `set_unit_choices`, `unit_keys`,
  `label_choice_keys`. Without the new arguments a line edit is as before.
- Panels: a `line-edit` description takes the new keys, and `"label_path"` / `"unit_path"` make the
  two choices values of the page, so number, unit and name are saved together and restored exactly,
  in any order. `get_base_value(path)` on pages and tabs gives the converted value. A name combo box
  takes part in the name column: the "=" follows it and the fields line up.
- Units with an upright micro sign: write the character, `"\\mathrm{µm}"`; it is upright with LaTeX
  and with mathtext (`\mu` is italic).
- `MathComboBox` (`sciwidgets.labels`): a combo box with math items, rendered like `MathLabel`
  (LaTeX or mathtext) and painted as vector SVG in the box and its list (no icons or pixmaps), so the
  items are as sharp as the `MathLabel`s beside them on any screen; keys per item, light and dark
  mode, greyed when disabled. Math rendering is now cached (`render_math_svg`): a label or item
  with the same text, size and color is rendered once per run.
- Disabled math labels are greyed: a `MathLabel` disabled by itself or through a parent (a
  disabled group, tab or field) now takes the palette's disabled text color, as Qt's own
  labels do, so the names ("λ =") and units ("(m)") of disabled fields grey with them. Before,
  only the alpha of the disabled color was used, which the Fusion and macOS styles keep at 1,
  so the labels stayed black. A label with an explicit `text_color` fades instead.
- Combo boxes with no name: `label=""` shows no lone "=" and keeps no room for a name, so the
  combo box starts at the left edge of its column (for choices whose items name them, such as
  "Wavelength" / "Frequency"). `set_label` can give it a name later.
- Profile editors: `"show_formula": false` leaves out the formula box (for an app that shows
  the formula itself); the Symmetric box's tooltip then explains the left and right widths.
- Math labels write one form for LaTeX and mathtext: without LaTeX, `\displaystyle\frac` is
  rendered as `\dfrac` and any other `\displaystyle` is left out (mathtext has no
  `\displaystyle`, LaTeX without amsmath no `\dfrac`). Before, such a label stayed empty when
  LaTeX was not installed.
- Toggles: `math_text` shows math after the checkbox text (a click on it toggles the box), and
  `set_text(text, math_text=None)` changes both at run time.

## 0.16.0 — 2026-12-12

- What's New, shared by the apps (`sciwidgets.app.whats_new`): after an update to a new minor or
  major version the app shows, once at start-up, the notes of every version since the one last
  dismissed, newest first, read from its own CHANGELOG.md (packaged with the app; `## Unreleased`
  is left out). A patch release does not show it. Closing it shows it again at the next start;
  "Don't show again" keeps it quiet (in `QSettings`) until the next minor or major version.
  `WhatsNew.show()` opens it on demand with the running series' notes and a "Show all versions"
  box; `AppHelp(..., changelog=...)` adds What's New to the Help menu and makes
  `help_.whats_new` (call `show_if_new()` at start-up). The changelog rules are in
  `sciwidgets.app.changelog` (no Qt). The documentation pictures of `sciwidgets.devtools` never
  show it (`SCIWIDGETS_NO_WHATS_NEW`).
- Profile editors, moved from Maxwell Bloch Studio so that several apps share them:
  `PulseProfileWidget` (a sum of N sech² pulses, amplitude, centre and width or left/right widths
  of each) and `StepProfileWidget` (a constant, or tanh-smoothed steps between N levels), with
  "Use same" switches, regular spacing of the centres (τ_p) and a Show values table. Units and
  names come from the description. Both are panel types, `{"type": "pulse", ...}` and
  `{"type": "step", ...}`, so apps no longer register them. `evaluate_pulse(value, x)` and
  `evaluate_step(value, x)` compute with numpy the profile a value describes.
  `python -m sciwidgets.params.profiles` shows both. Unlike Studio's step widget, `set_value`
  leaving an infinite constant level (N = 1 → N > 1) does not ask the user to confirm.
- `ParameterLineEdit` and `ParameterComboBox` have `set_label(label)`, as the sliders already had,
  and `ParameterPage` / `ParameterTabs` have `set_widget_label(path, label)`: a parameter's name can
  change while the app runs (e.g. n(r) → n(x) when the model changes); the column re-aligns.
- Number fields (`NumericLineEdit`, and so `ParameterLineEdit`) are never narrower than the longest
  text their format produces, measured with the field's own font plus the style's frame and margins:
  in a narrow panel `9.99805e+07` showed as `.99805e+07` (seen on macOS). `width_chars` still sets a
  fixed width, now measured the same way (its `pad` is extra pixels on top, default 0);
  `set_width_chars(None)` goes back to fitting the format.
- Python 3.13 added to the classifiers (the tests run on 3.10 and 3.13), so PyPI's Python badge shows it.

## 0.15.4 — 2026-10-23

- `set_sci_colors(app, ...)` no longer fails with "QListView.update() takes exactly one argument"
  when the app has a list or table view (seen on macOS): the redraw calls `QWidget.update` directly.

## 0.15.3 — 2026-10-23

- The update check and the download of updates use certifi's certificates (new dependency), as
  pip does. With Python from python.org on macOS they failed with CERTIFICATE_VERIFY_FAILED until
  its "Install Certificates" step had been run.

## 0.15.2 — 2026-10-23

- The update notice of an app updated from GitHub says in words what Update Now does, instead of
  showing its long command (the paths to the app's Python and token made the window very wide);
  the commands shown for other apps wrap instead of widening the window.

## 0.15.1 — 2026-10-23

- `FloatSlider`, `IntSlider`, `ArraySlider` and `MultiVariableSlider` have `set_unit(unit)` and
  `get_unit()`: the unit after the value can change while the app runs (e.g. seconds → days);
  `""` hides it, and a slider made without a unit can get one.

## 0.15.0 — 2026-10-23

- Apps can be updated from the GitHub Releases of a private repository instead of PyPI:
  `AppInfo(update_source="github")`. Each release carries the built wheel; the version, the notes
  and the wheel are read with a GitHub access token kept in the user's app-data folder
  (`token_path`, `read_token`, `save_token`). "Update Now" and `<app> update` run the new
  `python -m sciwidgets.app.github_install`, which downloads the newest wheel with the token and
  installs it with pip (no git, and no token in URLs or pip's records). A missing or refused token
  is asked for again from Check for Updates… (a refused one also at start-up), or with
  `<app> update --token`. PyPI stays the default, so existing apps are unchanged.

## 0.14.3 — 2026-10-23

- devtools: an animation keeps its colours when they change on the way (e.g. a switch to dark mode);
  the GIF palette is made from frames spread over the whole animation, not from the middle one.

## 0.14.2 — 2026-10-23

- Line edits and spin boxes have a visible edge in dark mode (Fusion's edge is a shade darker than
  the window); a field with focus keeps its highlight edge.
- Disabled values and field text are easier to read in dark mode.

## 0.14.1 — 2026-10-22

- Menu separators are visible in dark mode (Fusion drew them a shade darker than the menu).

## 0.14.0 — 2026-10-22

- `sciwidgets.devtools`: take an app's documentation pictures and animated GIFs with scripts. An app
  lists `Shot`s and `Gif`s in a small tool file and calls `main`; each item runs in a fresh process with
  empty settings, a script (`Player`: drag sliders, right-click, choose menu items, type into dialogs,
  press buttons, wait for a result) brings the app into the state to show, and the window is captured
  (on macOS with title bar and shadow) or recorded. `--dark` takes a picture in dark mode.
- The repo's `tools/screenshots.py` and `tools/gifs.py` became one `tools/figures.py` built on it.

## 0.13.1 — 2026-10-22

- The widgets' own colors can be changed: `set_sci_colors(app, value=..., range_label=..., marker=...,
  invalid=...)` with a (light, dark) pair, one color for both modes, `"accent"` (the system accent
  color) or `None` for the default; also `apply_sci_style(app, rules, colors={...})`. `sci_color(name)`
  and `DEFAULT_SCI_COLORS` are public.
- Slider default markers are a lighter red in dark mode (`#ff6b6b`).
- `QDoubleSpinBox` (and the date and time editors) get the value color like `QSpinBox` and `QLineEdit`
  (the rule is now on `QAbstractSpinBox`).
- The style sheet is also applied again when the accent color changes.

## 0.13.0 — 2026-10-22

- Dark mode for the parameter widgets (sliders, line edits, combo boxes, toggles) and math labels:
  - `MathLabel` text follows the palette's text color by default (`text_color=None`; it was black)
    and is drawn again when the palette changes. An explicit `text_color` is kept.
  - The style sheet uses a lighter blue for values and light grey range labels on a dark palette,
    and `apply_sci_style` applies it again by itself when the palette switches between light and dark.
  - A disabled slider groove is dark grey on a dark palette (it was a bright bar); the current row
    in a multi-slider's value list is dark blue.
  - New in `sciwidgets.style`: `set_color_scheme(app, "light" | "dark" | "system")`, `color_scheme()`,
    `is_dark()` and `dark_palette()`. The params and sliders demos have a Dark theme check box.
- Plots in dark mode (`sciwidgets.plot`):
  - `PlotCanvas` follows the application palette (`scheme="auto"`, new argument; `set_scheme`,
    `scheme()`, `shows_dark()`). In dark mode the frame (backgrounds, text, ticks, legend box) takes
    the colours of `axes_style["dark"]`; the figure background can be set with
    `figure.dark_facecolor`.
  - Colours too dark for the dark background are drawn lighter with their hue kept (black → light
    grey, blue → lighter blue); readable colours stay as they are. `dark_variant(color)` is public.
  - A curve, line marker or span can have its own dark colour: `dark_color` (curves, lines),
    `dark_facecolor`, `dark_edgecolor`, `dark_center_color` (spans), in the description, through
    `set_curve_style`/`set_span_style`, and in the style dialogs (Dark: Automatic / Own colour).
    They are saved in the config next to the light colours.
  - `export()` saves the light colours by default, also from a dark screen (`scheme="current"`
    for what is shown). `curve_color(id)` gives the colour drawn now; selectors and menu swatches
    use it.
  - `get_curve_style` and `get_span_style` also return the dark keys (`None` = automatic).
- Tables in dark mode (`sciwidgets.table`): `DataFrameView` follows the application palette. Light
  backgrounds (column, row and user colours) are shown darkened with their hue kept, too-dark text
  colours lighter; `DataFrameModel(dark_backgrounds=..., dark=...)`, `set_dark()`, `dark()`. A cell
  with a background and no text colour of its own gets black or white text, whichever reads better
  (in light mode too: white text on a dark background a user chose). The colour dialog starts from
  white / black, since stored colours are light-mode colours.
- New module `sciwidgets.colors`: `dark_variant`, `dark_fill`, `readable_text`, `contrast_ratio`
  (`dark_variant` is also in `sciwidgets.plot`).
- Light mode looks exactly as before.
- `python -m sciwidgets`: a showcase that uses the pieces together (a parameter panel from JSON driving a
  plot, a line-list table, menus, status bar, About, dark mode). It is the README's new top picture;
  the slider picture and animation moved to `docs/sliders.md`.
- `tools/gifs.py` (repo only) records the animations from scripted demo sessions: `showcase.gif` (new,
  under the README's top picture) and `sliders_demo.gif`.
- `tools/screenshots.py` (repo only) retakes the documentation pictures from the demos, with window
  frame and shadow on macOS (`pyobjc-framework-Quartz` in the `dev` extra there). New pictures:
  `table_demo.png`, and `theme_demo.png` (light and dark) in `docs/style.md`.

## 0.12.3 — 2026-10-21

- Updates: the notes of the newer versions only come from the app's own release tags (`v1.2.0` or
  `1.2.0`). A repository that also releases something else with tags of its own (Daftarche's
  `phone-v0.3.0`) no longer has those notes shown as the app's.

## 0.12.2 — 2026-10-19

- Updates: only one check runs at a time. Choosing Check for Updates… while the quiet start-up
  check was still running (or while its notice was open) showed the update notice twice; now the
  running check answers both.

## 0.12.1 — 2026-10-19

- About can ask to be cited: `AppHelp(..., citation=...)` (and `about_html(..., citation=...)`) adds
  a "Citing" paragraph — "If you use <app> in published work, please cite: …".

## 0.12.0 — 2026-10-19

- `sciwidgets.app.help.AppHelp`: the Help menu every app shares — User Guide (⌘?), the app's
  documents (`Document`, `DocumentMenu` for a submenu), Check for Updates… (⌘U), About — for a
  `MenuBarController` (`menu_items()` + `handle(id)`) or a plain `QMenu` (`add_to(menu)`).
- `sciwidgets.app.about`: the About text lists the libraries the app is built on, read from the
  installed metadata (the app's requirements and those of sciwidgets and mbsolver, with version
  and license, and Qt's own version), so it replaces an "About Qt" item.
- `docs/app.md`: the shortcuts the apps share, and the macOS keys to avoid.

## 0.11.4 — 2026-10-19

- `ParameterToggle`: the checkbox now starts at the left edge of its column (before, it
  was indented by half the slider names' width), and the formula label follows the
  checkbox text instead of sitting at the far right; spare width stays empty on the right.

## 0.11.3 — 2026-10-18

- Update Now right after a release: PyPI's download index can lag the new version for a
  few minutes, so pip found nothing new and the update stopped with "did not finish".
  Now the update runs again after 30 s, up to 5 times ("PyPI is still publishing …"),
  with a Stop button; `<app> update` in a terminal does the same.

## 0.11.2 — 2026-10-17

- Restart Now on macOS reopens the app's launcher (made by `install-app`), so the app
  comes back as itself instead of as "Python".

## 0.11.1 — 2026-10-17

- Update Now right after a release: pip no longer uses its cached list of PyPI versions
  (`--no-cache-dir`), so it sees the new version.
- An update counts as done only when the new version is really installed; otherwise the
  dialog (and `<app> update`) says so instead of "Updated to …".

## 0.11.0 — 2026-10-17

- New `sciwidgets.app`: an app's double-click launcher (macOS app, Windows Start menu, Linux menu entry; refreshed after updates) and its update check from PyPI (`<app> update` in the terminal; in the window a quiet check, Help ▸ Check for Updates…, the update notice with release notes, Update Now with progress and restart). The app describes itself once in an `AppInfo`. Moved here from Maxwell Bloch Studio and linecat, which had the same code. See `docs/app.md`.

## 0.10.4 — 2026-10-16

- PySide6 6.12.0 is skipped on Python < 3.12: it loses a reference to `None` every time a Python table model returns `None` from `data()`, which crashes the interpreter after enough table redraws.

## 0.10.3 — 2026-10-16

- `DataFrameModel` is about 3× faster when columns are sized: cells are read from a cached array, formatted text is cached, item roles are compared as integers.

## 0.10.2 — 2026-10-16

- Rich-text cells use the same selection colours as plain cells when the table has no focus.
- The table's window comes back to the front after the colour and font dialogs (macOS).

## 0.10.1 — 2026-10-16

- `ScrollableFigure` sizes the canvas from the figure's own dpi, so figures no longer open at half size on Retina screens.

## 0.10.0 — 2026-10-16

- `DataFrameModel(row_backgrounds=…)`: a background colour per row.

## 0.9.1 — 2026-10-16

- Table headers follow the table font; text columns that hold numbers sort numerically; per-column alignment with a header menu.

## 0.9.0 — 2026-10-16

- `sciwidgets.table`: `DataFrameModel` and `DataFrameView` (rich text, sorting, header menu with colours and font); needs `sciwidgets[table]`.
- `ScrollableFigure`, `center_on_screen`, `ParameterComboBox.set_items`.

## 0.8.1 — 2026-10-16

- Live preview in the curve and grid style dialogs.

## 0.8.0 — 2026-10-16

- Span style from the plot's right-click menu (fill, edge and centre line).

## 0.7.0 — 2026-10-15

- `sciwidgets.splash`: splash screen with the app name and version drawn on a picture, and start-up messages.

## 0.6.0 — 2026-10-14

- Test suite (pytest) and GitHub Action; `ParameterLineEdit(unit=…)`.

## 0.5.0 and earlier — 2026-10-12 to 2026-10-14

- 0.5.0: grid style dialog in the plot canvas.
- 0.4.x: `sciwidgets.plot` (`PlotCanvas` with twins, legends, markers, user styles, right-click menu, `CurveSelector`, `CurveCheckBox`).
- 0.3.0: `sciwidgets.panel` (`ParameterPage`, `ParameterTabs`, templates and defaults).
- 0.2.x: `sciwidgets.window` (`MenuBarController`, `StatusBarController`).
- 0.1.x: labels, sliders, parameter widgets, dialogs and style; 0.1.2 was the first PyPI release.
