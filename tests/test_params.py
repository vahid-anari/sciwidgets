import math

import numpy as np
import pytest

from sciwidgets.params import (
    ArraySlider, FloatRangeSlider, FloatSlider, IntSlider, MultiVariableSlider,
    NumericLineEdit, ParameterComboBox, ParameterLineEdit, ParameterToggle,
)


# ----- line edit, combo box, toggle -----
def test_line_edit_value_and_silent_setter(spy):
    w = ParameterLineEdit(label="t_0", init_val=5.0, val_fmt="{:.1f}", min_limit=0.0)
    s = spy(w.valueChanged)
    assert w.get_value() == 5.0
    w.set_value(2.5)
    assert w.get_value() == 2.5 and len(s) == 0


def test_line_edit_rejects_wrong_types():
    w = ParameterLineEdit(label="N", init_val=10, value_is_int=True)
    with pytest.raises(TypeError):
        w.set_value(1.5)
    with pytest.raises(TypeError):
        w.set_value(True)


def test_line_edit_unit_and_old_name():
    assert ParameterLineEdit(label="t", init_val=1.0, unit=r"\mathrm{s}")._unit_label is not None
    assert ParameterLineEdit(label="t", init_val=1.0, unit_label=r"\mathrm{s}")._unit_label is not None
    assert ParameterLineEdit(label="t", init_val=1.0)._unit_label is None
    with pytest.raises(TypeError):
        ParameterLineEdit(label="t", init_val=1.0, unit="s", unit_label="s")


def test_numeric_line_edit_rounds_to_format():
    e = NumericLineEdit(init_val=1.23456, val_fmt="{:.3g}")
    assert e.get_value() == pytest.approx(1.23)


def _text_area_needed(e, text):
    """Widget width that shows ``text`` in full: its advance plus QLineEdit's margins."""
    from PySide6.QtWidgets import QStyle, QStyleOptionFrame
    opt = QStyleOptionFrame()
    e.initStyleOption(opt)
    contents = e.style().subElementRect(QStyle.SE_LineEditContents, opt, e)
    frame = e.width() - contents.width()      # frame, border and padding of the style
    tm = e.textMargins()
    return e.fontMetrics().horizontalAdvance(text) + frame + tm.left() + tm.right() + 2 * 2


@pytest.mark.parametrize("value", [9.99805e+07, -9.99999e+99])
def test_line_edit_fits_six_digit_sci_text_when_squeezed(qapp, value):
    """A field squeezed by a narrow panel still shows its whole text."""
    from sciwidgets.panel import ParameterPage
    page = ParameterPage({"column": [{"row": [
        {"type": "line-edit", "path": "a", "label": r"\nu_0", "init_val": value, "unit": r"\mathrm{Hz}"},
        {"type": "line-edit", "path": "b", "label": r"\nu_1", "init_val": value, "unit": r"\mathrm{Hz}"},
    ]}]})
    page.show()
    page.resize(50, 200)                      # narrower than the page can be
    qapp.processEvents()
    for path in ("a", "b"):
        e = page.get_widget(path)._line_edit
        assert e.text() == "{:0.6g}".format(value)
        assert e.width() >= _text_area_needed(e, e.text())
        # and for the widest text the format can produce
        assert e.width() >= _text_area_needed(e, "-9.99999e+99")
    page.close()


def test_line_edit_width_chars_option(qapp):
    e = NumericLineEdit(init_val=1.0, width_chars=4)
    e.show()
    qapp.processEvents()
    narrow = e.width()
    assert narrow >= _text_area_needed(e, "0000")
    e.set_width_chars(None)                   # back to fitting the format
    qapp.processEvents()
    assert e.minimumSizeHint().width() > narrow
    e.close()


def test_combo_box():
    w = ParameterComboBox(label="t", items=["d", "h", "s"])
    w.set_value("h")
    assert w.get_value() == "h"
    with pytest.raises(ValueError):
        w.set_value("years")


def test_toggle(spy):
    w = ParameterToggle(text="Normalize", checked=True)
    s = spy(w.valueChanged)
    w.set_value(False)
    assert w.get_value() is False and len(s) == 0


def test_toggle_layout_starts_left_with_label_after_text(qapp):
    """Checkbox at the left edge, label right after it, spare width on the right."""
    w = ParameterToggle(text="Normalize", label_on="a = b", label_off="a = c", checked=False)
    w.set_name_width(200)                       # a column's name width does not indent it
    w.resize(800, w.sizeHint().height())
    w.show()
    qapp.processEvents()
    check, label = w._check.geometry(), w._stack.geometry()
    assert check.left() == 0
    assert 0 <= label.left() - check.right() <= 20
    assert label.right() < 400
    w.close()


# ----- sliders -----
def test_float_slider_value_config_and_silence(spy):
    w = FloatSlider(label="T_1", min_val=0.1, max_val=10.0, init_val=1.0, val_fmt="{:.2f}")
    values, configs = spy(w.valueChanged), spy(w.configChanged)
    w.set_value(2.5)
    assert w.get_value() == 2.5
    cfg = w.get_config()
    assert cfg["min_val"] == 0.1 and cfg["max_val"] == 10.0
    w.set_config({**cfg, "max_val": 20.0, "no_such_key": 1})   # unknown keys are ignored
    assert w.get_config()["max_val"] == 20.0
    assert len(values) == 0 and len(configs) == 0


def test_float_slider_infinity():
    w = FloatSlider(label="T_2", min_val=0.1, max_val=10.0, init_val="+inf", min_limit=0.0)
    assert w.get_value() == math.inf and w.get_special_value() == "+inf"
    w.set_value(2.5)
    assert w.get_value() == 2.5
    w.set_value("+inf")
    assert w.get_value() == math.inf


def test_float_slider_hard_limit():
    w = FloatSlider(label="T", min_val=0.1, max_val=10.0, init_val=1.0,
                    min_limit=0.0, min_limit_inclusive=False)
    with pytest.raises(ValueError):
        w.set_value(0.0)


def test_int_slider():
    w = IntSlider(label="N_z", min_val=10, max_val=1000, init_val=200)
    w.set_value(300)
    assert w.get_value() == 300 and isinstance(w.get_value(), int)


def test_array_slider():
    w = ArraySlider(label="z", arr_length=51, min_val=0.0, max_val=1.0, init_index=25)
    assert w.get_value() == {"arr_length": 51, "index": 25}
    w.set_value({"arr_length": 11, "index": 10})
    assert w.get_value() == {"arr_length": 11, "index": 10}


def test_range_slider_value_dict_and_partial_set():
    w = FloatRangeSlider(label=r"\nu", min_val=6.60, max_val=6.75, init_vals=(6.65, 6.70), val_fmt="{:.3f}")
    v = w.get_value()
    assert v["use_margins"] is False and tuple(v["range"]) == (6.65, 6.7)
    w.set_value({"range": (6.66, 6.69)})
    assert tuple(w.get_value()["range"]) == (6.66, 6.69)
    w.set_value({"use_margins": True, "margins": (5, 5)})
    v = w.get_value()
    assert v["use_margins"] is True and tuple(v["margins"]) == (5, 5)
    assert tuple(v["range"]) == (6.66, 6.69)   # untouched


def test_multi_variable_slider():
    w = MultiVariableSlider(label=r"\tau_k", html_label="τ<sub>k</sub>", min_val=0.0, max_val=100.0,
                            init_vals=[10, 25, 40, "+inf", 80], val_fmt="{:.1f}", min_limit=0.0)
    np.testing.assert_array_equal(w.get_arr_values(), [10, 25, 40, np.inf, 80])
    w.set_index(1)
    assert w.get_index() == 1 and w.get_value() == 25
    w.set_value(30.0)
    assert w.get_arr_values()[1] == 30.0


def test_combo_box_set_items(spy):
    w = ParameterComboBox(label="t", items=["d", "h", "s"])
    s = spy(w.valueChanged)
    w.set_value("h")
    w.set_items(["h", "m", "s"])
    assert w.get_value() == "h" and w.items() == ["h", "m", "s"]
    w.set_items(["a", "b"], current="b")
    assert w.get_value() == "b"
    w.set_items(["x", "y"])
    assert w.get_value() == "x" and len(s) == 0
    with pytest.raises(ValueError):
        w.set_items([])


def test_slider_set_unit(spy):
    """An app that switches time units shows the new unit after the value; the value is untouched."""
    s = FloatSlider(label="T_1", unit=r"\mathrm{s}", min_val=1.0, max_val=10.0, init_val=5.0)
    widths, values = spy(s.valueWidthChanged), spy(s.valueChanged)
    assert s.get_unit() == r"\mathrm{s}"
    s.set_unit(r"\mathrm{yr}")
    assert s.get_unit() == r"\mathrm{yr}" and s.get_value() == 5.0 and len(values) == 0
    assert s._unit_label._text == r"$(\mathrm{yr})$" and not s._unit_label.isHidden()
    s.set_unit("")
    assert s._unit_label.isHidden()
    bare = IntSlider(label="n", min_val=1, max_val=9, init_val=3)       # made without a unit
    bare.set_unit(r"\mathrm{d}")
    assert bare._unit_label is not None and not bare._unit_label.isHidden()
    assert bare._value_and_unit_layout.indexOf(bare._unit_label) == 1    # after the value
    assert len(widths) >= 1


def test_combo_box_without_name_keeps_no_room():
    w = ParameterComboBox(label="", items=["Wavelength", "Frequency"])
    assert w._label.isHidden() and w._effective_name_width() == 0
    w.set_name_width(40)                       # a column's shared width does not apply
    assert w._effective_name_width() == 0
    w.set_label("x")
    assert not w._label.isHidden() and w._effective_name_width() >= 40


def test_toggle_math_text(qapp, spy):
    w = ParameterToggle(text="Time unit", math_text="T = \\tau_R", checked=True)
    s = spy(w.valueChanged)
    assert not w._math.isHidden()
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtCore import QEvent
    ev = QMouseEvent(QEvent.MouseButtonPress, QPointF(2, 2), QPointF(2, 2), Qt.LeftButton,
                     Qt.LeftButton, Qt.NoModifier)
    w._math.mousePressEvent(ev)                # a click on the math toggles the box
    assert w.get_value() is False and s.calls[-1] == (False,)
    w.set_text("Ignore diffraction")
    assert w._check.text() == "Ignore diffraction" and w._math.isHidden()
    assert ParameterToggle(text="a")._math.isHidden()
