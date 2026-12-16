# Plot canvas

A Matplotlib canvas for Qt windows, built from a plain description of panels
and curves — for example a section of a JSON settings file. The app then only
feeds data by curve id. Import from `sciwidgets.plot`.

<img src="figures/plot_demo.png" width="900" alt="Plot demo">

Run `python -m sciwidgets.plot` to try it: right-click any panel for the style
menu, left-click the top panel to move the highlighted window.

## A first canvas

```python
from sciwidgets.plot import PlotCanvas

canvas = PlotCanvas({
    "layout": {"mosaic": [["flux"], ["profile"]], "height_ratios": [3, 1], "sharex": True},
    "styles": {"data": {"linestyle": "", "marker": "o", "markersize": 3, "color": "k"},
               "model": {"linewidth": 1.25}},
    "panels": {
        "flux": {
            "primary": "flux",
            "legend": {"loc": "upper right"},
            "curves": {
                "data": {"label": "data", "style": "data"},
                "flux": {"label": "F", "unit": "Jy", "style": "model", "props": {"color": "b"}},
            },
        },
        "profile": {
            "x": {"label": "t", "unit": "d"},
            "curves": {"pump": {"label": "\\Lambda", "style": "model"}},
        },
    },
})
layout.addWidget(canvas)

canvas.set_curve_data("data", t_obs, f_obs)
canvas.set_curve_data("flux", t, f)
canvas.redraw()
```

Labels and units are math text without `$`; the y axis above reads
`F (Jy)`. Pass `usetex=True` to render them with your system LaTeX.

## Layout

| Key | Meaning |
|-----|---------|
| `mosaic` | rows of panel ids, `"."` for an empty cell; a panel spanning two cells is just its id twice, e.g. `[["flux", "flux"], ["profile", "spectrum"]]` |
| `height_ratios`, `width_ratios` | relative sizes of rows and columns |
| `hspace`, `wspace` | spacing between panels |
| `sharex` | `true` for all panels, or a list of panel ids; only the lowest shared panel shows x tick labels |

`figure` takes Matplotlib `Figure` arguments (`figsize`, `dpi`, `facecolor`,
...) and `margins` (`left`, `right`, `bottom`, `top`).

## Panels and curves

| Panel key | Meaning |
|-----------|---------|
| `curves` | `{id: {...}}`, see below; ids are unique across the figure |
| `x`, `y` | `{"label", "unit", "scale", "lim"}` |
| `primary` | the curve whose colour the zero line and the horizontal grid take, and whose label names the y axis (unless `y` has a label) |
| `select` | `"one"`: one curve at a time, see below |
| `legend` | Matplotlib legend arguments; no key, no legend |
| `zero_line` | draw a line at y = 0 (default `true`) |
| `grid` | line properties of the horizontal grid lines |
| `twin` | a second axis sharing the panel, see below |

| Curve key | Meaning |
|-----------|---------|
| `label`, `unit` | math text for the axis label |
| `legend` | legend text (default: the label) |
| `name` | plain text for menus and selectors (default: the id), e.g. `"Λₙ"` |
| `style` | a named style from `styles` |
| `props` | Matplotlib line properties, overriding the style |

**One curve at a time.** With `"select": "one"`, a panel shows a single curve;
`select_curve(panel, id)` switches, `None` shows none and hides the axis
numbers. The shown curve is the primary one, so label, zero line and grid
follow it. A `CurveSelector` (below) does this from a combo box.

**Twins.** `"twin": {"curves": {...}}` adds a y axis on the right
(`"axis": "x"`, the default) or an x axis on top (`"axis": "y"`). A twin takes
`curves`, `x`/`y`, `primary`, `select`, `zero_line` and `grid` like a panel and
is addressed as `"<panel>.twin"`, e.g. `set_limits("profile.twin", y=(-1, 1))`.

## Markers

Lines and bands across panels, e.g. to highlight a time window:

```json
"markers": {
  "window": {"kind": "vspan", "panels": ["flux", "profile"], "at": [30, 50],
             "name": "Time window", "center": "center", "props": {"color": "b", "alpha": 0.1}},
  "center": {"kind": "vline", "panels": "all", "at": 40, "props": {"color": "r"}}
}
```

Kinds: `vline`, `hline` (a position) and `vspan`, `hspan` (`[lo, hi]`);
`"panels": "all"` means every panel, not the twins. Move one with
`set_marker("window", (60, 80))`; also `add_marker`, `set_marker_visible`,
`remove_marker`. `name` is the plain text the right-click menu shows
(default: the id). `center` makes a line marker the span's centre line, so
its style is edited with the span (moving and showing it stay separate).

### Span style

The user can change a span's look from the right-click menu (see below):
fill colour and opacity, edge colour and opacity, edge width and edge line
(`"None"` for no edge), and for a span with a centre line also the line's
colour, opacity, width and line style. Fill and edge have separate
opacities, so a light fill can have a clearly visible edge. From code:

```python
canvas.set_span_style("window", facecolor="#2ca02c", alpha=0.15,
                      edgecolor="#2ca02c", edge_alpha=0.8, linewidth=1.0, linestyle="--",
                      center_color="k", center_alpha=0.6, center_linewidth=0.75,
                      center_linestyle="-")
canvas.get_span_style("window")      # all keys (the center_* ones with a centre line)
canvas.default_span_style("window")  # as the description gives it
canvas.set_span_center("window", "center")  # link a line from code (None unlinks)
```

Keys not given keep their value. Only `vspan` and `hspan` markers have a
span style; other lines (`vline`, `hline`) keep the `props` of the description.
`spanStyleChanged` sends the marker id after every change.

## Methods

| Method | Meaning |
|--------|---------|
| `set_curve_data(id, x, y)`, `clear_curve(id)` | data |
| `set_curve_visible(id, bool)`, `select_curve(panel, id)` | visibility |
| `set_axis_visible(panel, bool)` | show or hide a whole panel or twin |
| `set_curve_style(id, **props)`, `get_curve_style(id)` | colour (and `dark_color`), line, marker |
| `curve_color(id)` | the colour a curve is drawn with now (light or dark mode) |
| `set_limits(panel, x=..., y=...)`, `get_limits(panel)` | axis limits |
| `set_label(panel, "x" or "y", label, unit)` | axis label |
| `set_grid(panel, visible, which="major", direction="y")` | grid lines |
| `set_legend_visible(panel, bool)` | legend |
| `set_grid_style(linestyle=..., linewidth=..., alpha=...)`, `get_grid_style()` | style of all grid lines |
| `set_span_style(id, **props)`, `get_span_style(id)`, `span_ids()` | fill and edge of a span |
| `export(path, scheme="light")` | save as PDF, PNG, SVG, ... (from the extension); light colours unless `scheme="current"` or `"dark"` |
| `set_scheme("auto" | "light" | "dark")`, `scheme()`, `shows_dark()` | light and dark mode |
| `redraw()` | schedule a redraw after changes |
| `axes(panel)`, `line(id)` | the Matplotlib objects, for anything else |

For a figure of your own (e.g. a report page), `style_axes(ax)` gives any
axes the canvas' look and returns its zero line.

## Shared axis style

Ticks point inwards on all sides with minor ticks, y numbers use scientific
notation with an offset when large or small. `axes_style` overrides single
keys of `DEFAULT_AXES_STYLE`:

```json
"axes_style": {
  "offset_math": true,
  "label_font": {"fontsize": 13, "fontname": "Times New Roman"},
  "ticks": {"labelsize": 11, "right": false},
  "zero_line": {"color": "k", "linestyle": "--", "alpha": 0.6}
}
```

`"offset_math": true` writes the offset above an axis as ×10⁻⁹ instead of
`1e-9`. It applies to this canvas only (no need to change Matplotlib's global
`axes.formatter.use_mathtext`), and is off by default so existing plots keep
their look.

## Light and dark mode

The canvas follows the application palette (`scheme="auto"`, the default),
so it turns dark with macOS Dark Mode or `sciwidgets.style.set_color_scheme`,
and back. `PlotCanvas(description, scheme="light")` or `set_scheme("light")`
keeps a plot light.

In dark mode:

- **The frame** takes the colours of `axes_style["dark"]`: figure and axes
  backgrounds, text (labels, tick numbers, legend), axes edges and ticks,
  legend box. The figure background can also be given as
  `"figure": {"facecolor": "floralwhite", "dark_facecolor": "#2b2a27"}`.
- **Colours too dark for the dark background** (contrast below 3 against the
  axes background) are drawn lighter with their hue kept: black becomes light
  grey, blue a lighter blue, navy a pale blue. Colours that already read well
  stay exactly as they are. `dark_variant(color)` gives the colour used.
- **An own dark colour** replaces the automatic one: `"dark_color"` in a curve's
  style or props, or in a line marker's props; `"dark_facecolor"` and
  `"dark_edgecolor"` (or `"dark_color"` for both) in a span's props:

```json
"flux": {"label": "F", "props": {"color": "b", "dark_color": "#88ccff"}}
```

The style dialogs show the light colour and, next to it, **Dark: Automatic**
or **Own colour** with its own colour button. `get_curve_style` and
`get_span_style` return the light colours plus `dark_color`
(`dark_facecolor`, `dark_edgecolor`, `dark_center_color`), `None` meaning
automatic; colour swatches in menus and selectors show the colour drawn now.

Exports are light by default, also when the screen is dark, since they go
into papers: `export(path, scheme="current")` saves what is on screen.

## What the user changes, and saving it

Right-clicking a panel opens a menu: the style of the curve under the mouse,
every curve's style (colour, line, width, marker, size) and visibility, grids,
a grid style for the whole figure (line, width, opacity; the colours stay
automatic), the legend, and the style of the spans on the panel ("<name>
style…", or a "Span style" submenu when there are several). Curves and
spans show their colour swatch. The style dialogs (curve, grid, span) show
each change at once; Cancel puts the old style back.
`context_menu=False` turns the menu off.

`get_config()` returns only what differs from the description, as plain data
you can store (e.g. in `QSettings` as JSON):

```python
{"curves": {"flux": {"color": "#d62728", "linewidth": 2.0}, "fit": {"visible": False}},
 "axes": {"flux": {"y_major": True}, "spectrum": {"legend": False}},
 "grid_style": {"linestyle": ":", "alpha": 0.5},
 "markers": {"window": {"facecolor": "#2ca02c", "alpha": 0.2}}}
```

Own dark-mode colours appear as `dark_color` (curves) and `dark_facecolor`,
`dark_edgecolor`, `dark_center_color` (spans) next to the light ones; a
config saved before dark mode existed loads as before, with automatic dark
colours.

`set_config(cfg)` restores it, `reset_config()` returns to the description.
As with the parameter widgets, `configChanged` is emitted for user changes only,
setters are silent, and unknown curves or keys are ignored, so a saved config
still loads after the description changes. Selection, limits and twin
visibility are not part of it; they belong to the app.

## Selector and check box

```python
from sciwidgets.plot import CurveCheckBox, CurveSelector

profile = CurveSelector(canvas, "profile", none_text="None")   # select: one panel
show_w = CurveCheckBox(canvas, "w", axis="profile.twin")         # hides the twin
```

Both show each curve's colour and follow colour changes. `CurveSelector`
emits `curveSelected(id)` when the user chooses; `set_current(id)` is silent.

## ScrollableFigure

A figure that keeps its own size inside a scroll area, for drawings that are
taller or wider than the window (level diagrams, long time series). The
mouse wheel scrolls; zoom factors scale the figure.

```python
from matplotlib.figure import Figure
from sciwidgets.plot import ScrollableFigure

fig = Figure(figsize=(12, 20), dpi=100)
area = ScrollableFigure(fig)
area.set_zoom(1.5, 1.0)       # horizontal, vertical; 1.0 = the figure's own size
area.set_zoom(vertical=2.0)   # one factor at a time
area.center()                 # horizontal scroll bar to the middle
area.canvas.mpl_connect("motion_notify_event", on_move)
area.set_figure(other_fig)    # swap the figure, zoom kept
```

The canvas size is the figure size in inches times the figure's own dpi (in
logical pixels, the same on Retina and ordinary screens), times the zoom
factors; `canvas_size()` returns
it in logical pixels and `zoom()` the factors.
