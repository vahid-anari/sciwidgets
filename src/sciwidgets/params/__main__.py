"""Demo for the params subpackage: ``python -m sciwidgets.params``."""

import sys

from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFormLayout, QFrame, QLabel, QVBoxLayout, QWidget,
)

from sciwidgets.params.combo_box import ParameterComboBox
from sciwidgets.params.line_edit import ParameterLineEdit
from sciwidgets.params.numeric_line_edit import NumericLineEdit
from sciwidgets.params.toggle import ParameterToggle
from sciwidgets.style import apply_sci_style, is_dark, set_color_scheme


_C = 299792458.0  # speed of light, m/s

LENGTH_UNITS = [(r"\mathrm{m}", 1.0, "m"), (r"\mathrm{mm}", 1e-3, "mm"),
                ("\\mathrm{µm}", 1e-6, "um"), (r"\mathrm{nm}", 1e-9, "nm")]
FREQUENCY_UNITS = [(r"\mathrm{Hz}", 1.0, "Hz"), (r"\mathrm{MHz}", 1e6, "MHz"),
                   (r"\mathrm{GHz}", 1e9, "GHz"), (r"\mathrm{THz}", 1e12, "THz")]
TIME_UNITS = [(r"\mathrm{s}", 1.0, "s"), (r"\mathrm{h}", 3600.0, "h"),
              (r"\mathrm{d}", 86400.0, "d"), (r"\mathrm{yr}", 3.15576e7, "yr")]
RATE_UNITS = [(r"\mathrm{s}^{-1}", 1.0, "1/s"), (r"\mathrm{yr}^{-1}", 1.0 / 3.15576e7, "1/yr")]


def choice_widgets(parent=None) -> list:
    """Return line edits with a fixed unit, a unit to choose, and a name and unit to choose.

    A value is the number in the row; ``get_base_value()`` gives it in the base unit (m, m, s).
    """
    length = ParameterLineEdit(
        label="L", init_val=0.025, unit=r"\mathrm{m}", min_limit=0.0, min_limit_inclusive=False, parent=parent,
    )
    radius = ParameterLineEdit(
        label="w_0", init_val=540.0, unit_choices=LENGTH_UNITS, init_unit="um",
        min_limit=0.0, min_limit_inclusive=False, parent=parent,
    )
    line = ParameterLineEdit(
        init_val=44.9, min_limit=0.0, min_limit_inclusive=False, parent=parent,
        label_choices=[
            {"key": "wavelength", "label": r"\lambda", "unit_choices": LENGTH_UNITS},
            {"key": "frequency", "label": r"\nu", "unit_choices": FREQUENCY_UNITS, "reciprocal": _C},
        ],
        init_unit="mm",
    )
    decay = ParameterLineEdit(
        init_val=20.0, min_limit=0.0, min_limit_inclusive=False, parent=parent,
        label_choices=[
            {"key": "lifetime", "label": r"\tau_0", "unit_choices": TIME_UNITS},
            {"key": "einstein_a", "label": "A", "unit_choices": RATE_UNITS, "reciprocal": 1.0},
        ],
        init_unit="yr",
    )
    return [length, radius, line, decay]


def _demo_main() -> int:
    """Run the params demo window.

    Returns:
        int: Qt application exit code.
    """
    app = QApplication(sys.argv)
    apply_sci_style(app)

    win = QWidget()
    win.setWindowTitle("Params demo")
    layout = QVBoxLayout(win)

    # --- NumericLineEdit ------------------------------------------------
    f_edit = NumericLineEdit(
        init_val=1.0, val_fmt="{:0.3g}", min_limit=-100.0,
        width_chars=11, max_length=10,
    )
    i_edit = NumericLineEdit(
        init_val=1, value_is_int=True, min_limit=-100, max_limit=100,
        width_chars=10, max_length=9,
    )
    committed = QLabel("")
    f_edit.valueChanged.connect(lambda v: committed.setText(f"float: {v}"))
    i_edit.valueChanged.connect(lambda v: committed.setText(f"int: {v}"))

    form = QFormLayout()
    form.addRow("Integer [-100, 100]:", i_edit)
    form.addRow("Float [-100, ∞):", f_edit)
    form.addRow("Last committed:", committed)
    layout.addLayout(form)
    # --- Simple parameter widgets ----------------------------------------
    t_edit = ParameterLineEdit(
        label="t", init_val=5, val_fmt="{:0.1f}", unit=r"\mathrm{s}",
        min_limit=0.0, min_limit_inclusive=False, parent=win,
    )
    n_edit = ParameterLineEdit(label=r"A_\alpha", init_val=5, value_is_int=True, parent=win)
    unit = ParameterComboBox(
        label="t", items=["T₀", "d", "h", "m", "S", "ms", "µs", "ns"], parent=win,
    )
    unit.set_value("ns")
    toggle = ParameterToggle(
        text="Normalize to max",
        label_on=r"F = I_\mathrm{res} / \max(I_\mathrm{res}) \times I_\mathrm{scale}",
        label_off=r"F = I_\mathrm{res} \times I_\mathrm{scale}",
        parent=win,
    )
    plain = ParameterToggle(text="Plain checkbox (no labels)", checked=False, parent=win)

    # --- Name and unit chosen from combo boxes (values stay in the base unit) ---
    choices = choice_widgets(win)
    for w in choices[1:]:
        w.unitChanged.connect(lambda key, w=w: print("unit", key, "base value still", w.get_base_value()))
        w.labelChoiceChanged.connect(lambda key, w=w: print("name", key, "base value still", w.get_base_value()))

    # Align the name column the way a panel would
    widgets = [t_edit, n_edit, *choices, unit, toggle, plain]
    name_w = max(w.get_name_width() for w in widgets)
    for w in widgets:
        w.set_name_width(name_w)
        w.valueChanged.connect(lambda v, w=w: print(type(w).__name__, v))
        layout.addWidget(w)

    layout.addStretch(1)

    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setFrameShadow(QFrame.Sunken)
    layout.addWidget(line)
    dark = QCheckBox("Dark theme")
    dark.setChecked(is_dark())
    dark.toggled.connect(lambda on: set_color_scheme(app, "dark" if on else "light"))
    layout.addWidget(dark)

    win.adjustSize()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(_demo_main())
