import math

import numpy as np
import pytest
from PySide6.QtGui import QPalette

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


# ----- line edit with name and unit choices -----
C = 299792458.0
LENGTHS = [(r"\mathrm{m}", 1.0, "m"), (r"\mathrm{cm}", 1e-2, "cm"), (r"\mathrm{mm}", 1e-3, "mm"),
           ("\\mathrm{µm}", 1e-6, "um")]
FREQS = [(r"\mathrm{Hz}", 1.0, "Hz"), (r"\mathrm{GHz}", 1e9, "GHz")]


def _line(**kwargs):
    """λ or ν; the base quantity is the wavelength in m. Starts as 0.01 m."""
    return ParameterLineEdit(
        label_choices=[
            {"key": "wavelength", "label": r"\lambda", "unit_choices": LENGTHS},
            {"key": "frequency", "label": r"\nu", "unit_choices": FREQS, "reciprocal": C},
        ], **{"init_val": 0.01, **kwargs})


def _type(w, text):
    """Type a number into the field and commit it, as Enter does."""
    w._line_edit.setText(text)
    w._line_edit.editingFinished.emit()


def _pick(combo, key):
    """Choose a combo-box item the way the user does."""
    index = combo.keys().index(key)
    combo.setCurrentIndex(index)
    combo.activated.emit(index)


def test_math_combo_box_keys_and_signal(qapp, spy):
    from PySide6.QtCore import Qt
    from sciwidgets.labels import MathComboBox
    box = MathComboBox([r"\lambda", (r"\nu", "frequency")])
    s = spy(box.currentKeyChanged)
    assert box.keys() == [r"\lambda", "frequency"] and box.current_key() == r"\lambda"
    assert all(box.itemText(i) == "" and box.itemIcon(i).isNull() for i in range(box.count()))   # painted, no icons
    assert [box.itemData(i, Qt.AccessibleTextRole) for i in range(box.count())] == [r"\lambda", r"\nu"]
    box.set_current_key("frequency")                       # silent
    assert box.current_key() == "frequency" and len(s) == 0
    _pick(box, r"\lambda")
    _pick(box, r"\lambda")                                 # the same item again: no signal
    assert s.calls == [(r"\lambda",)]
    box.set_items([("a", 1), ("b", 2)], current=2)         # old key gone: `current`
    assert box.current_key() == 2 and len(s) == 1
    box.set_items([("b", 2), ("c", 3)])                    # old key kept
    assert box.current_key() == 2
    with pytest.raises(ValueError):
        box.set_current_key(9)
    with pytest.raises(ValueError):
        box.set_items([("a", 1), ("b", 1)])


def _ink(image, background=None):
    """Return the color of the pixel of an image farthest from its background (the first pixel by default)."""
    from PySide6.QtGui import QColor
    bg = QColor(background) if background is not None else image.pixelColor(0, 0)

    def far(c):
        return abs(c.red() - bg.red()) + abs(c.green() - bg.green()) + abs(c.blue() - bg.blue()) + abs(c.alpha() - bg.alpha())
    return max((image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())), key=far)


def _close(color, rgba, tol=40):
    from PySide6.QtGui import QColor
    want = QColor.fromRgbF(*rgba)
    return all(abs(a - b) <= tol for a, b in zip(color.getRgb()[:3], want.getRgb()[:3]))


def test_math_combo_box_sizes_and_cache(qapp):
    from PySide6.QtWidgets import QComboBox
    from sciwidgets.labels import MathComboBox, math_combo_box as mcb
    from sciwidgets.labels.math_label import render_math_svg
    plain = QComboBox()
    plain.addItem("mm")
    box = MathComboBox([r"\mathrm{m}", r"\mu\mathrm{m}", r"\tau_0"])
    assert box.sizeHint().height() == plain.sizeHint().height()        # as tall as an ordinary combo box
    slot = box._layout()
    tall = MathComboBox([r"\mu\mathrm{m}", r"\displaystyle\frac{a}{b}"])    # taller only where an item needs it
    assert tall.sizeHint().height() >= tall._layout()[1] + 4 > plain.sizeHint().height()
    assert box.sizeHint().width() <= slot[0] + 40                      # no room for text it does not have
    wide = MathComboBox([r"\mathrm{a\ much\ longer\ unit}"])
    assert wide._layout()[0] > slot[0] and wide.sizeHint().width() > box.sizeHint().width()
    assert box.width_for_items([r"\mathrm{a\ much\ longer\ unit}"]) == wide.sizeHint().width()
    assert box.minimumSizeHint() == box.sizeHint()

    # a second box with the same items renders nothing again, also when painted
    box.grab()
    svgs, renderers = render_math_svg.cache_info().misses, mcb._item_renderer.cache_info().misses
    again = MathComboBox([r"\mathrm{m}", r"\mu\mathrm{m}", r"\tau_0"])
    again.grab()
    assert render_math_svg.cache_info().misses == svgs and mcb._item_renderer.cache_info().misses == renderers
    assert again._layout() == slot and again.sizeHint() == box.sizeHint()


def test_math_combo_box_paints_vectors_not_pixmaps(qapp, monkeypatch):
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QImage, QPainter, QPixmap
    from sciwidgets.labels import MathComboBox, math_combo_box as mcb
    box = MathComboBox([r"\mathrm{m}", r"\lambda"])
    assert all(box.itemIcon(i).isNull() for i in range(box.count()))
    assert box.itemDelegate() is box._delegate and isinstance(box._delegate, mcb._MathItemDelegate)
    box.setStyleSheet("QComboBox { padding: 1px; }")                   # a style change keeps the delegate
    box.setStyleSheet("")
    assert box.itemDelegate() is box._delegate

    # painting at ratio 2 renders the SVG at paint time, into the 2x device
    painted = []
    original = mcb._item_renderer
    monkeypatch.setattr(mcb, "_item_renderer", lambda *a: painted.append(a) or original(*a))
    size = box.sizeHint()
    box.resize(size)
    hi = QPixmap(size * 2)
    hi.setDevicePixelRatio(2.0)
    hi.fill(Qt.white)
    box.render(hi)
    assert painted and painted[-1][0] == r"$\mathrm{m}$"
    lo = QPixmap(size)
    lo.fill(Qt.white)
    box.render(lo)
    # the 2x picture has detail of its own: not the 1x one blown up (2x2 blocks of one color)
    hi_img = hi.toImage().convertToFormat(QImage.Format_RGB32)
    up = lo.toImage().convertToFormat(QImage.Format_RGB32).scaled(hi_img.size(), Qt.IgnoreAspectRatio,
                                                                  Qt.FastTransformation)
    field = range(4, 2 * min(size.width() - 20, 30)), range(4, 2 * size.height() - 4)
    split = sum(1 for x in field[0][::2] for y in field[1][::2]
                if len({hi_img.pixel(x + i, y + j) for i in (0, 1) for j in (0, 1)}) > 1)
    assert split > 10 and hi_img != up

    # the list's rows: room for the item, as tall as the box at least (or the item + 2)
    view = box.view()
    width, height, _ = box._layout()
    ordinary = box._hint_for_slot(0, 0).height()
    for i in range(box.count()):
        hint = view.sizeHintForRow(i)
        assert hint >= max(height + 2, ordinary)
    tall = MathComboBox([r"\mu\mathrm{m}", r"\displaystyle\frac{a}{b}"])
    assert tall.view().sizeHintForRow(1) >= tall._layout()[1] + 2 > ordinary
    assert box._delegate.sizeHint(_view_option(view), box.model().index(0, 0)).width() >= width


def _view_option(view):
    from PySide6.QtWidgets import QStyleOptionViewItem
    opt = QStyleOptionViewItem()
    opt.initFrom(view)
    opt.widget = view
    return opt


def test_math_combo_box_colors(qapp, monkeypatch):
    from PySide6.QtGui import QColor
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QStyle
    from sciwidgets.labels import MathComboBox
    box = MathComboBox([r"\mathrm{m}", r"\mathrm{mm}"])
    pal = box.palette()
    want = {"normal": pal.color(QPalette.Active, QPalette.ButtonText).getRgbF(),
            "disabled": pal.color(QPalette.Disabled, QPalette.ButtonText).getRgbF(),
            "selected": pal.color(QPalette.Active, QPalette.HighlightedText).getRgbF()}
    assert box._current_colors() == tuple(want[k] for k in ("normal", "disabled", "selected"))
    vpal = box.view().palette()                            # the list's rows: Text, as an item view
    assert box._current_colors("list")[:2] == (vpal.color(QPalette.Active, QPalette.Text).getRgbF(),
                                               vpal.color(QPalette.Disabled, QPalette.Text).getRgbF())
    # macOS gives text colors 85 % opacity: the items are painted opaque, as a MathLabel's text
    mac = QPalette(pal)
    mac.setColor(QPalette.Active, QPalette.ButtonText, QColor(0, 0, 0, 216))
    mac.setColor(QPalette.Active, QPalette.HighlightedText, QColor(255, 255, 255, 216))
    box.setPalette(mac)
    normal, _, selected = box._current_colors()
    assert normal == (0.0, 0.0, 0.0, 1.0) and selected == (1.0, 1.0, 1.0, 1.0)
    box.setPalette(pal)
    for state, rgba in want.items():                       # each state in its color, on a clear canvas
        img = QImage(60, 30, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        box._paint_item(p, 1, QRect(0, 0, 60, 30), state)
        p.end()
        ink = _ink(img, Qt.transparent)
        assert ink.alpha() > 200 and _close(ink, rgba), state

    # the closed box: normal, or grey when disabled
    box.resize(box.sizeHint())
    assert _close(_ink(box.grab().toImage().copy(4, 3, 20, box.height() - 6)), want["normal"])
    box.setEnabled(False)
    img = box.grab().toImage().copy(4, 3, 20, box.height() - 6)
    assert _close(_ink(img), want["disabled"], 60)
    box.setEnabled(True)

    # the list: selected rows take HighlightedText, disabled rows the disabled grey
    seen = []
    monkeypatch.setattr(box, "_paint_item",
                        lambda painter, row, rect, state, place: seen.append((row, state, place)))
    view = box.view()
    for flags, expected in ((QStyle.State_Enabled | QStyle.State_Selected, "selected"),
                            (QStyle.State_Enabled, "normal"), (QStyle.State_None, "disabled")):
        opt = _view_option(view)
        opt.rect = QRect(0, 0, 60, 24)
        opt.state = flags
        img = QImage(60, 24, QImage.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        box._delegate.paint(p, opt, box.model().index(1, 0))
        p.end()
        assert seen[-1] == (1, expected, "list")


def test_math_combo_box_follows_the_palette(qapp):
    from sciwidgets.labels import MathComboBox
    from sciwidgets.style import set_color_scheme
    box = MathComboBox([r"\lambda"])
    box.show()
    qapp.processEvents()
    light = box._current_colors()
    try:
        set_color_scheme(qapp, "dark")
        qapp.processEvents()
        qapp.processEvents()
        assert box._current_colors() != light and box._current_colors()[0][:3] == (1.0, 1.0, 1.0)
        ink = _ink(box.grab().toImage().copy(4, 3, 16, box.height() - 6))
        assert ink.red() > 200 and ink.green() > 200                       # painted in the new color
    finally:
        set_color_scheme(qapp, "system")
        qapp.processEvents()
        qapp.processEvents()
    assert box._current_colors() == light
    box.close()


def test_line_edit_without_choices_is_unchanged():
    w = ParameterLineEdit(label="t", init_val=1.0, unit=r"\mathrm{s}")
    assert type(w._line_edit) is NumericLineEdit
    assert w._name_combo is None and w._unit_combo is None and w._eq_label is None
    assert w._gl.columnCount() == 4 and w._gl.itemAtPosition(0, 1).widget() is w._line_edit
    assert w.get_unit() is None and w.get_label_choice() is None
    assert w.unit_keys() == [] and w.label_choice_keys() == []
    for call in (lambda: w.set_unit("s"), lambda: w.set_label_choice("t"),
                 lambda: w.set_unit_choices([("s", 1.0)])):
        with pytest.raises(TypeError):
            call()
    with pytest.raises(TypeError):
        ParameterLineEdit(label="t", init_val=1.0, init_unit="s")


def test_line_edit_value_is_the_number_in_the_chosen_unit(spy):
    w = ParameterLineEdit(label="L", init_val=10.0, unit_choices=LENGTHS, init_unit="mm")
    values, units = spy(w.valueChanged), spy(w.unitChanged)
    assert w.get_value() == 10.0 and w.get_unit() == "mm" and w.get_base_value() == 10.0 * 1e-3
    assert w._line_edit.text() == "10"
    w.set_unit("cm")                                       # silent setter: the number converts
    assert w._line_edit.text() == "1" and w.get_value() == 1.0 and w.get_base_value() == 0.01
    assert len(values) == 0 and len(units) == 0
    _pick(w._unit_combo, "um")                             # the user picks: unitChanged, then valueChanged
    assert w._line_edit.text() == "10000" and w.get_value() == 10000.0 and w.get_base_value() == 0.01
    assert units.calls == [("um",)] and values.calls == [(10000.0,)]
    _type(w, "250")                                        # the value is the number as typed
    assert w.get_value() == 250.0 and values.calls[-1] == (250.0,) and w.get_base_value() == 250 * 1e-6
    w.set_value(44.9)                                      # a number in the current unit, silent
    assert w.get_value() == 44.9 and w._line_edit.text() == "44.9" and len(values) == 2
    w.set_base_value(2.0)                                  # the base unit, silent
    assert w.get_base_value() == 2.0 and w.get_value() == 2e6 and w._line_edit.text() == "2e+06"
    assert len(values) == 2
    with pytest.raises(ValueError):
        w.set_unit("parsec")
    assert w.unit_keys() == ["m", "cm", "mm", "um"]
    assert ParameterLineEdit(label="L", init_val=1.0, unit_choices=[(r"\mathrm{m}", 1.0)]).get_unit() == r"\mathrm{m}"
    plain = ParameterLineEdit(label="t", init_val=1.5)     # without choices the base value is the value
    plain.set_base_value(2.5)
    assert plain.get_base_value() == plain.get_value() == 2.5


def test_line_edit_converted_numbers_keep_precision_without_float_noise():
    w = ParameterLineEdit(label="L", init_val=44.9, unit_choices=LENGTHS, init_unit="mm", val_fmt="{:.3g}")
    assert 44.9 * 1e-3 / 1e-6 != 44900.0                   # the plain arithmetic has noise
    w.set_unit("um")
    assert w.get_value() == 44900.0
    w.set_unit("cm")
    assert w.get_value() == 4.49
    w.set_value(1.23456789)                                # kept in full, shown rounded to the format
    assert w.get_value() == 1.23456789 and w._line_edit.text() == "1.23"
    w.set_unit("um")
    assert w.get_value() == 12345.6789 and w._line_edit.text() == "1.23e+04"


@pytest.mark.parametrize("number", [6.7, 44.9, 0.1, 1 / 3, 123456.789, 2.2e-7, 6.668519])
def test_line_edit_way_back_is_exact(spy, number):
    """Unit and name away and back, by setters or picks, give the same number again."""
    awkward = [("a", 1.0, "one"), ("b", 0.3, "three-tenths"), ("c", 1 / 7, "seventh"), ("d", 86400.0 * 365.25, "yr")]
    w = ParameterLineEdit(init_unit="seventh", init_val=number, label_choices=[
        {"key": "x", "label": "x", "unit_choices": awkward},
        {"key": "y", "label": "y", "unit_choices": awkward, "reciprocal": C},
        {"key": "z", "label": "z", "unit_choices": [("e", 0.7, "e")],
         "to_base": lambda v: v ** 3, "from_base": lambda v: v ** (1 / 3)}])
    base = w.get_base_value()
    for unit in ("three-tenths", "yr", "one", "seventh"):
        w.set_unit(unit)
    assert w.get_value() == number
    _pick(w._name_combo, "y")
    _pick(w._unit_combo, "three-tenths")
    _pick(w._name_combo, "z")
    _pick(w._name_combo, "y")
    _pick(w._unit_combo, "yr")
    _pick(w._name_combo, "x")                              # x was last shown in "seventh"
    assert w.get_unit() == "seventh" and w.get_value() == number and w.get_base_value() == base
    assert w._line_edit.text() == "{:0.6g}".format(number)
    # the same from the other side: a number typed for ν comes back after a look at λ
    w.set_label_choice("y")
    w.set_unit("three-tenths")
    _type(w, repr(number))
    typed = w.get_value()                                  # rounded to the format, as typed numbers are
    w.set_label_choice("x")
    w.set_unit("yr")
    w.set_label_choice("y")
    assert w.get_unit() == "three-tenths" and w.get_value() == typed


def test_line_edit_untouched_field_keeps_the_value(spy):
    value = 0.012345678901234567                           # more digits than the field shows
    w = _line(init_val=value)
    s = spy(w.valueChanged)
    w._line_edit.editingFinished.emit()                    # leaving the field untouched changes nothing
    _type(w, w._line_edit.text())                          # nor does typing what is shown
    assert w.get_value() == value and len(s) == 0
    _type(w, "0.02")
    assert w.get_value() == 0.02 and s.calls == [(0.02,)]


def test_line_edit_label_choice_converts_and_remembers_units(spy):
    w = _line(init_val=10.0, init_unit="mm")
    events = []
    w.valueChanged.connect(lambda v: events.append(("value", v, w.get_unit(), w.get_label_choice())))
    w.labelChoiceChanged.connect(lambda k: events.append(("name", k, w.get_value())))
    w.unitChanged.connect(lambda k: events.append(("unit", k, w.get_value())))
    assert w.get_label_choice() == "wavelength" and w.label_choice_keys() == ["wavelength", "frequency"]
    _pick(w._name_combo, "frequency")                      # first time: the first unit of ν
    hz = float("{:.15g}".format(C / 0.01))
    assert w.get_unit() == "Hz" and w.get_value() == hz and w.get_base_value() == 10.0 * 1e-3
    # name, then unit, then the value last; the widget is in its new state inside every handler
    assert events == [("name", "frequency", hz), ("unit", "Hz", hz), ("value", hz, "Hz", "frequency")]
    assert w._unit_combo.keys() == ["Hz", "GHz"]
    _pick(w._unit_combo, "GHz")
    assert events[-2:] == [("unit", "GHz", hz / 1e9), ("value", hz / 1e9, "GHz", "frequency")]
    _type(w, "30")                                         # 30 GHz
    assert w.get_value() == 30.0 and w.get_base_value() == C / 30e9
    assert events[-1] == ("value", 30.0, "GHz", "frequency")
    _pick(w._name_combo, "wavelength")                     # back: the unit last used for λ
    assert w.get_unit() == "mm" and w.get_value() == float("{:.15g}".format(C / 30e9 / 1e-3))
    count = len(events)
    w.set_label_choice("frequency")                        # silent; GHz was last used for ν
    assert w.get_unit() == "GHz" and w.get_value() == 30.0 and w._line_edit.text() == "30"
    assert len(events) == count
    with pytest.raises(ValueError):
        w.set_unit("mm")                                   # not a unit of ν
    with pytest.raises(ValueError):
        w.set_label_choice("energy")
    with pytest.raises(TypeError):
        w.set_label("x")                                   # the name is chosen, not set


def test_line_edit_choice_of_a_zero_still_reports_the_value(spy):
    """valueChanged closes every choice by the user, also when the number stays the same."""
    w = ParameterLineEdit(label="L", init_val=0.0, unit_choices=LENGTHS)
    s = spy(w.valueChanged)
    _pick(w._unit_combo, "mm")
    assert s.calls == [(0.0,)]


def test_line_edit_plain_name_choices_and_functions(spy):
    """Without a conversion a choice is another name for the same number; functions convert."""
    w = ParameterLineEdit(init_val=4.0, unit=r"\mathrm{s}", label_choices=[
        ("tau", r"\tau_0"), ("t1", "T_1"),
        {"key": "rate", "label": "A", "unit": r"\mathrm{s}^{-1}",
         "to_base": lambda a: 1.0 / a, "from_base": lambda t: 1.0 / t}])
    assert w.get_unit() is None and not w._unit_combo.isVisibleTo(w)
    w.set_label_choice("t1")
    assert w.get_value() == 4.0 and w._unit_label._text == r"$(\mathrm{s})$"
    w.set_label_choice("rate")
    assert w.get_value() == 0.25 and w._unit_label._text == r"$(\mathrm{s}^{-1})$"
    s = spy(w.valueChanged)
    _type(w, "0.5")
    assert w.get_value() == 0.5 and w.get_base_value() == 2.0 and s.calls == [(0.5,)]
    _type(w, "0")                                          # 1/0: no value, the text is not committed
    assert w.get_value() == 0.5 and len(s) == 1
    with pytest.raises(ValueError):
        w.set_value(0.0)


def test_line_edit_limits_stay_in_the_base_unit(spy):
    w = ParameterLineEdit(label="d", init_val=2.0, min_limit=0.0, min_limit_inclusive=False, max_limit=0.3,
                          unit_choices=[("a", 0.1, "tenth"), ("b", 1.0, "one")])
    s = spy(w.valueChanged)
    _type(w, "3")                                          # 3 x 0.1 = 0.30000000000000004: still the limit
    assert w.get_value() == 3.0 and w.get_base_value() == 0.3 and s.calls == [(3.0,)]
    for text in ("3.001", "0", "-1"):                      # above the maximum; the excluded minimum; below
        _type(w, text)
        assert w.get_value() == 3.0 and len(s) == 1
    assert w._line_edit._message_limits == (0.0, pytest.approx(3.0), False, True)
    w.set_unit("one")
    assert w._line_edit._message_limits == (0.0, 0.3, False, True) and w.get_value() == 0.3
    _type(w, "0.25")
    assert w.get_value() == 0.25
    for bad in (0.0, 0.31, -1.0, math.inf):                # set_value: a number in the unit, limits in base
        with pytest.raises(ValueError):
            w.set_value(bad)
        with pytest.raises(ValueError):
            w.set_base_value(bad)
    w.set_unit("tenth")
    w.set_value(3.0)                                       # 0.3 in base
    with pytest.raises(ValueError):
        w.set_value(3.5)
    assert w.get_value() == 3.0
    with pytest.raises(ValueError):
        ParameterLineEdit(label="d", init_val=5.0, max_limit=0.3, unit_choices=[("a", 0.1)])


def test_line_edit_limits_through_a_decreasing_conversion(spy):
    """λ in (0, 0.3] m is ν in [c/0.3, ∞): the limits swap sides and keep their inclusiveness."""
    w = _line(min_limit=0.0, min_limit_inclusive=False, max_limit=0.3)
    w.set_label_choice("frequency")
    w.set_unit("GHz")
    lo, hi, lo_inc, hi_inc = w._line_edit._message_limits
    assert lo == pytest.approx(C / 0.3 / 1e9) and hi is None and lo_inc
    s = spy(w.valueChanged)
    before = w.get_value()
    _type(w, "0.5")                                        # below c/0.3 = 0.999 GHz: λ would be 0.6 m
    _type(w, "0")                                          # λ would be infinite
    _type(w, "-2")
    assert len(s) == 0 and w.get_value() == before and w.get_base_value() == 0.01
    _type(w, "1")
    assert w.get_value() == 1.0 and w.get_base_value() == C / 1e9
    with pytest.raises(ValueError):
        w.set_value(0.5)
    assert w._line_edit._min_limit == 0.0                  # the field keeps no room for a minus sign

    open_end = _line(min_limit=0.01, min_limit_inclusive=False, init_val=0.02)
    open_end.set_label_choice("frequency")                 # λ > 0.01 m  <=>  0 < ν < c/0.01
    assert open_end._line_edit._message_limits == (0.0, pytest.approx(C / 0.01), False, False)
    assert not open_end._accepts_shown(C / 0.01) and open_end._accepts_shown(C / 0.011)


def test_line_edit_choices_with_zero_inf_and_nan(spy):
    w = _line()
    s = spy(w.valueChanged)
    w.set_value(0.0)                                       # λ = 0
    assert w._line_edit.text() == "0"
    w.set_label_choice("frequency")
    assert w._line_edit.text() == "inf" and w.get_value() == math.inf      # ν = c/0
    w._line_edit.editingFinished.emit()                    # leaving the field is fine and changes nothing
    assert w._line_edit._can_commit() and w.get_base_value() == 0.0
    w.set_label_choice("wavelength")
    assert w.get_value() == 0.0
    w.set_value(math.inf)
    assert w._line_edit.text() == "inf" and w.get_base_value() == math.inf
    w.set_label_choice("frequency")
    assert w._line_edit.text() == "0"
    w.set_value(math.nan)
    assert w._line_edit.text() == "nan" and math.isnan(w.get_value()) and math.isnan(w.get_base_value())
    w._line_edit.editingFinished.emit()
    assert math.isnan(w.get_value()) and len(s) == 0
    for bad in ("1", True, None):
        with pytest.raises(TypeError):
            w.set_value(bad)
        with pytest.raises(TypeError):
            w.set_base_value(bad)


def test_line_edit_choice_argument_errors():
    with pytest.raises(TypeError, match="integer"):
        ParameterLineEdit(label="N", init_val=1, value_is_int=True, unit_choices=[("a", 1)])
    with pytest.raises(TypeError, match="integer"):
        ParameterLineEdit(init_val=1, value_is_int=True, label_choices=[("a", "a")])
    with pytest.raises(TypeError):
        ParameterLineEdit(label="x", init_val=1.0, label_choices=[("a", "a")])       # label and label_choices
    for scale in (0.0, -1.0, math.inf, "1"):
        with pytest.raises((TypeError, ValueError)):
            ParameterLineEdit(label="x", init_val=1.0, unit_choices=[("a", scale)])
    with pytest.raises(ValueError):
        ParameterLineEdit(label="x", init_val=1.0, unit_choices=[("a", 1.0, "k"), ("b", 2.0, "k")])
    with pytest.raises(ValueError):
        ParameterLineEdit(label="x", init_val=1.0, unit_choices=[("a", 1.0)], init_unit="b")
    with pytest.raises(TypeError):
        ParameterLineEdit(init_val=1.0, label_choices=[{"key": "a", "label": "a", "to_base": abs}])
    with pytest.raises(ValueError):
        ParameterLineEdit(init_val=1.0, label_choices=[("a", "a"), ("a", "b")])
    with pytest.raises(ValueError):
        ParameterLineEdit(init_val=1.0, label_choices=[("a", "a")], init_label_choice="b")
    assert not hasattr(ParameterLineEdit, "get_shown_value")


def test_line_edit_set_unit_choices_and_set_label(spy):
    w = ParameterLineEdit(label="L", init_val=44.9, unit_choices=LENGTHS, init_unit="cm")
    s = spy(w.valueChanged)
    w.set_unit_choices([(r"\mathrm{km}", 1e3, "km"), (r"\mathrm{cm}", 1e-2, "cm")])
    assert w.unit_keys() == ["km", "cm"] and w.get_unit() == "cm" and w.get_value() == 44.9   # kept: still there
    w.set_unit_choices([(r"\mathrm{m}", 1.0, "m"), (r"\mathrm{dm}", 0.1, "dm")], current="dm")
    assert w.get_unit() == "dm" and w.get_value() == 4.49 and w._line_edit.text() == "4.49"
    w.set_unit_choices([(r"\mathrm{m}", 1.0, "m"), (r"\mathrm{dm}", 0.5, "dm")])       # the same key, another size
    assert w.get_value() == 0.898 and w.get_base_value() == 44.9 * 1e-2
    w.set_unit_choices([(r"\mathrm{m}", 1.0, "m")])
    assert w.get_unit() == "m" and w.get_value() == 0.449 and len(s) == 0
    with pytest.raises(ValueError):
        w.set_unit_choices([])
    names = spy(w.nameWidthChanged)
    w.set_label(r"L_\mathrm{sample}")                      # a fixed name can still be changed
    assert len(names) == 1 and w.get_name_width() == w._label.sizeHint().width()

    line = _line()
    line.set_unit_choices([(r"\mathrm{THz}", 1e12, "THz")], label_choice="frequency")
    assert line.get_unit() == "m"
    line.set_label_choice("frequency")
    assert line.get_unit() == "THz"


def test_line_edit_wheel_on_the_unit_keeps_a_typed_number(spy):
    """Text typed but not committed is taken over, in the old unit, before the unit changes."""
    w = ParameterLineEdit(label="L", init_val=10.0, unit_choices=LENGTHS, init_unit="mm")
    values = spy(w.valueChanged)
    w._line_edit.setText("20")
    _pick(w._unit_combo, "cm")
    assert values.calls == [(20.0,), (2.0,)]               # typed in mm, then converted to cm
    assert w.get_value() == 2.0 and w._line_edit.text() == "2" and w.get_base_value() == 20 * 1e-3


def test_math_label_micro_sign_is_upright_in_both_engines():
    """A unit is written with the µ character; LaTeX gets a text-mode µ, mathtext the character."""
    from sciwidgets.labels import math_label as ml
    assert ml._for_latex("$\\mathrm{µm}$") == "$\\mathrm{\\mbox{\\textmu}m}$"
    assert ml._for_mathtext("$\\mathrm{µm}$") == "$\\mathrm{µm}$"
    assert ml.render_math_svg("$\\mathrm{µm}$", 18.0, 0.0, "black", False)


def test_line_edit_choices_layout_focus_and_disabled(qapp):
    from PySide6.QtCore import Qt
    w, plain = _line(), ParameterLineEdit(label="t", init_val=1.0, unit=r"\mathrm{s}")
    for row in (w, plain):
        row.set_name_width(150)                            # as a panel column does
        row.show()
    qapp.processEvents()
    name, eq, edit, unit = w._name_combo, w._eq_label, w._line_edit, w._unit_combo
    left = plain._line_edit.geometry().left()
    assert name.geometry().right() + 1 == eq.geometry().left()             # "=" right after the name
    assert eq.geometry().right() + 1 == edit.geometry().left() == left     # the field where a plain row has it
    assert 0 <= unit.geometry().left() - edit.geometry().right() <= 8
    assert abs(name.height() - edit.height()) <= 2 and abs(unit.height() - edit.height()) <= 2
    assert name._layout()[1] <= name.height() - 4                          # the item is not cut
    # tab order: name -> field -> unit
    assert name.nextInFocusChain() is edit
    chain, nxt = [], edit.nextInFocusChain()
    while nxt is not unit and len(chain) < 10:
        chain.append(nxt)
        nxt = nxt.nextInFocusChain()
    assert nxt is unit and not any(c.focusPolicy() & Qt.TabFocus for c in chain)
    width = w.sizeHint().width()
    w.set_label_choice("frequency")                        # room was kept for the widest unit list
    qapp.processEvents()
    assert w.sizeHint().width() == width and edit.geometry().left() == left
    w.setEnabled(False)
    qapp.processEvents()
    assert not name.isEnabled() and not unit.isEnabled() and not edit.isEnabled()
    assert eq._rendered_color == eq.palette().color(QPalette.Disabled, QPalette.WindowText).getRgbF()
    w.close()
    plain.close()


# ----- plain range for S formats on sliders -----
def test_slider_plain_from(spy):
    from sciwidgets.panel import widget_from_spec
    from sciwidgets.params import FloatRangeSlider, FloatSlider
    s = FloatSlider("r", 0.0001, 100.0, init_val=0.25, val_fmt="{:.3S}", plain_from=0.001)
    assert s.get_plain_from() == 0.001
    assert s._value_label.text() == "0.250"
    calls = spy(s.valueChanged)
    s.set_value(3.0)
    assert s._value_label.text() == "3.00" and len(calls) == 0
    s.set_plain_from(None)                      # back to the default rule, labels redrawn
    assert s._value_label.text() == "3"
    assert s._min_label.text() == "1.00×10<sup>-4</sup>"
    with pytest.raises(ValueError, match="plain_from"):
        s.set_plain_from(-1)
    r = FloatRangeSlider("r", 0.0001, 100.0, init_vals=(0.087, 3.0), val_fmt="{:.3S}", plain_from=0.001)
    assert (r._value_lo_label.text(), r._value_hi_label.text()) == ("0.0870", "3.00")
    w = widget_from_spec({"type": "float-slider", "label": "r", "min_val": 0.0001, "max_val": 100.0,
                          "init_val": 0.25, "val_fmt": "{:.3S}", "plain_from": 0.001})
    assert w._value_label.text() == "0.250"
    for widget in (s, r, w):
        widget.deleteLater()
