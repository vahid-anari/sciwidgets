"""Demo of the profile editors: ``python -m sciwidgets.params.profiles``."""

import sys

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import QApplication, QTabWidget, QVBoxLayout, QWidget

from sciwidgets.params.profiles import (
    PulseProfileWidget,
    StepProfileWidget,
    evaluate_pulse,
    evaluate_step,
)
from sciwidgets.style import apply_sci_style

_WIDTH = {"min_val": 0.0, "max_val": 20.0, "init_vals": [5.0], "min_limit": 0.0}

PULSE = {
    "f": r"\Lambda", "x": r"\tau", "arr_length": 3,
    "a": {"label": r"\Lambda", "html_label": "Λ", "min_val": 0.0, "max_val": 1.0,
          "init_vals": [0.5, 0.8, 0.3]},
    "x0": {"label": r"\tau_0", "html_label": "τ<sub>0</sub>", "unit": "T_0",
           "min_val": 0.0, "max_val": 300.0, "init_vals": [50.0, 120.0, 200.0]},
    "w": {"label": "w", "html_label": "w", "unit": "T_0", **_WIDTH},
    "wl": {"label": "w_l", "html_label": "w<sub>l</sub>", "unit": "T_0", **_WIDTH},
    "wr": {"label": "w_r", "html_label": "w<sub>r</sub>", "unit": "T_0", **_WIDTH},
    "xp": {"label": r"\tau_p", "unit": "T_0", "min_val": 0.0, "max_val": 150.0, "init_val": 70.0},
    "same_a": {"label": "Use Same Λ"}, "same_w": {"label": "Use Same w"},
    "same_wl": {"label": "Use Same wₗ"}, "same_wr": {"label": "Use Same wᵣ"},
    "use_xp": {"label": "Use τₚ"},
}

STEP = {
    "f": "T_1", "x": r"\tau", "arr_length": 2,
    "y": {"label": "T_1", "html_label": "T<sub>1</sub>", "unit": "T_0", "min_val": 1.0,
          "max_val": 100.0, "init_vals": [45.0, 20.0], "min_limit": 0, "min_limit_inclusive": False},
    **{k: v for k, v in PULSE.items() if k in ("x0", "w", "wl", "wr", "xp", "same_w", "same_wl",
                                                "same_wr", "use_xp")},
}


def _demo_main() -> int:
    """Run the demo window.

    Returns:
        int: Qt application exit code.
    """
    app = QApplication(sys.argv)
    apply_sci_style(app)

    x = np.linspace(0.0, 300.0, 3001)
    fig = Figure(figsize=(7, 3), layout="constrained")
    canvas = FigureCanvasQTAgg(fig)
    ax = fig.add_subplot(111)
    (line,) = ax.plot(x, np.zeros_like(x))
    span = ax.axvspan(0.0, 0.0, alpha=0.2)
    ax.set_xlabel(r"$\tau$")

    tabs = QTabWidget()
    editors = [(PulseProfileWidget(PULSE), evaluate_pulse), (StepProfileWidget(STEP), evaluate_step)]
    for (editor, _), title in zip(editors, ("Pulse", "Step")):
        tabs.addTab(editor, title)

    def redraw(*_args) -> None:
        editor, evaluate = editors[tabs.currentIndex()]
        y = evaluate(editor.get_value(), x)
        line.set_ydata(y)
        finite = y[np.isfinite(y)]
        lo, hi = (finite.min(), finite.max()) if finite.size else (0.0, 1.0)
        pad = 0.1 * (hi - lo) or 1.0
        ax.set_ylim(lo - pad, hi + pad)
        x0, wl, wr = editor.get_current_span()
        wl, wr = max(wl, 0.5), max(wr, 0.5)
        span.set_x(x0 - wl)
        span.set_width(wl + wr)
        canvas.draw_idle()

    for editor, _ in editors:
        editor.valueChanged.connect(redraw)
    tabs.currentChanged.connect(redraw)

    win = QWidget()
    win.setWindowTitle("Profile editors demo")
    layout = QVBoxLayout(win)
    layout.addWidget(canvas, 1)
    layout.addWidget(tabs, 0)
    redraw()
    win.resize(1200, 750)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(_demo_main())
