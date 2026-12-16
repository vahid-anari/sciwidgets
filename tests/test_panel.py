import pytest

from sciwidgets.panel import ParameterPage, ParameterTabs, register_type, widget_from_spec
from sciwidgets.params import FloatSlider, ParameterLineEdit, ParameterToggle, ParameterWidgetBase

GRID = {"column": [
    {"group": "Time grid", "column": [
        {"type": "float-slider", "path": "grid.t_max", "label": "t_\\mathrm{max}",
         "min_val": 1, "max_val": 1000, "init_val": 200},
        {"type": "int-slider", "path": "grid.nt", "label": "N_t",
         "min_val": 100, "max_val": 100000, "init_val": 4000}]},
    {"row": [{"type": "toggle", "path": "normalize", "text": "Normalize"}, {"stretch": 1}]},
]}


def test_widget_from_spec():
    w = widget_from_spec({"type": "float-slider", "label": "t_0", "unit": "\\mathrm{s}",
                          "min_val": 0, "max_val": 10, "init_val": 2.5, "val_fmt": "{:.2f}"})
    assert isinstance(w, FloatSlider) and w.get_value() == 2.5


def test_widget_from_spec_unit_on_line_edit():
    w = widget_from_spec({"type": "line-edit", "label": "\\nu", "init_val": 1.0, "unit": "\\mathrm{MHz}"})
    assert isinstance(w, ParameterLineEdit) and w._unit_label is not None


def test_misspelled_key_names_the_path():
    with pytest.raises(TypeError, match="maxval"):
        ParameterPage({"column": [{"type": "float-slider", "path": "grid.t_max", "label": "t",
                                   "min_val": 0, "maxval": 10}]})


def test_page_values_flat_by_path(spy):
    page = ParameterPage(GRID)
    assert page.paths() == ["grid.t_max", "grid.nt", "normalize"]
    values = page.get_value()
    assert values["grid.t_max"] == 200 and values["grid.nt"] == 4000
    s = spy(page.valueChanged)
    page.set_value({"grid.nt": 5000, "not.a.path": 1})        # unknown paths are ignored
    assert page.get_value()["grid.nt"] == 5000 and len(s) == 0


def test_config_round_trip():
    page = ParameterPage(GRID)
    cfg = page.get_config()
    cfg["grid.t_max"]["max_val"] = 2000.0
    other = ParameterPage(GRID)
    other.set_config(cfg)
    assert other.get_config()["grid.t_max"]["max_val"] == 2000.0


def test_templates_and_defaults():
    desc = {
        "templates": {"window": {"type": "range-slider", "min_val": 0, "max_val": 100,
                                 "init_vals": [10, 60], "val_fmt": "{:.1f}"}},
        "defaults": {"val_fmt": "{:.3S}"},
        "tabs": [{"id": "display", "title": "Display", "layout": {"column": [
            {"template": "window", "path": "display.t", "label": "t"},
            {"template": "window", "path": "display.f", "label": "F", "max_val": 200},
            {"group": "Inner", "defaults": {"val_fmt": "{:.2f}"}, "column": [
                {"template": "window", "path": "display.g", "label": "G"}]},
            {"type": "toggle", "path": "display.log", "text": "Log"},
        ]}}],
    }
    cfg = ParameterTabs(desc).get_config()
    assert cfg["display.f"]["max_val"] == 200          # the widget's own key wins
    assert cfg["display.t"]["max_val"] == 100          # from the template
    assert cfg["display.t"]["val_fmt"] == "{:.3S}"     # outer defaults beat the template
    assert cfg["display.g"]["val_fmt"] == "{:.2f}"     # inner defaults beat outer ones
    # the toggle does not accept val_fmt, so the defaults skip it without error


def test_defaults_typo_is_an_error():
    with pytest.raises((ValueError, TypeError)):
        ParameterPage({"defaults": {"val_fmtt": "{:.2f}"}, "column": [
            {"type": "float-slider", "path": "a", "label": "a", "min_val": 0, "max_val": 1}]})


def test_tabs():
    tabs = ParameterTabs({"tabs": [
        {"id": "grid", "title": "Grid", "layout": GRID},
        {"id": "other", "title": "Other", "layout": {"column": [
            {"type": "line-edit", "path": "x", "label": "x", "init_val": 1.0}]}},
    ]})
    assert tabs.tab_ids() == ["grid", "other"]
    assert set(tabs.get_value()) == {"grid.t_max", "grid.nt", "normalize", "x"}
    tabs.set_tab_enabled("other", False)
    assert isinstance(tabs.page("other").get_widget("x"), ParameterLineEdit)


def test_register_type():
    class Answer(ParameterWidgetBase):
        def __init__(self, answer=42, parent=None):
            super().__init__(parent)
            self._v = answer

        def get_value(self):
            return self._v

        def _validate_value(self, value):
            return value

        def _apply_value(self, value):
            self._v = value

    register_type("answer-test", Answer, replace=True)
    page = ParameterPage({"column": [{"type": "answer-test", "path": "q", "answer": 7}]})
    assert page.get_value() == {"q": 7}


def test_set_widget_label_realigns_the_column():
    page = ParameterPage({"column": [
        {"type": "line-edit", "path": "a", "label": "a", "init_val": 1.0},
        {"type": "combo-box", "path": "n", "label": "n(r)", "items": ["Gaussian", "Flat-top"]},
    ]})
    edit, combo = page.get_widget("a"), page.get_widget("n")
    before = combo.get_name_width()
    page.set_widget_label("n", "n(x,\\ y)\\ \\mathrm{density}")
    assert combo.get_name_width() > before
    assert edit._effective_name_width() == combo.get_name_width()     # column re-aligned
    page.set_widget_label("a", "\\alpha")
    assert page.get_value() == {"a": 1.0, "n": "Gaussian"}


# ----- line edits with name and unit choices -----
_C = 299792458.0
_LENGTHS = [["\\mathrm{m}", 1.0, "m"], ["\\mathrm{mm}", 1e-3, "mm"], ["\\mathrm{µm}", 1e-6, "um"]]
_FREQS = [["\\mathrm{Hz}", 1.0, "Hz"], ["\\mathrm{GHz}", 1e9, "GHz"]]
CHOICES = {"column": [
    {"type": "line-edit", "path": "length", "label": "L", "init_val": 2.0, "unit": "\\mathrm{m}"},
    {"type": "line-edit", "path": "waist", "unit_path": "waist.unit", "label": "w_0", "init_val": 500.0,
     "unit_choices": _LENGTHS, "init_unit": "um"},
    {"type": "line-edit", "path": "line", "label_path": "line.shown", "unit_path": "line.unit",
     "init_val": 44.9, "init_unit": "mm", "min_limit": 0, "min_limit_inclusive": False, "max_limit": 1.0,
     "label_choices": [
         {"key": "wavelength", "label": "\\lambda", "unit_choices": _LENGTHS},
         {"key": "frequency", "label": "\\nu", "unit_choices": _FREQS, "reciprocal": _C}]},
    {"type": "line-edit", "path": "t1", "label": "T_1", "init_val": 1.0},
]}


def test_spec_with_choices_is_plain_json():
    import json
    w = widget_from_spec(json.loads(json.dumps(CHOICES["column"][2])))     # label_path / unit_path are the panel's
    assert w.label_choice_keys() == ["wavelength", "frequency"] and w.unit_keys() == ["m", "mm", "um"]
    assert w.get_value() == 44.9 and w.get_unit() == "mm"
    w.set_label_choice("frequency")
    assert w.get_value() == pytest.approx(_C / 0.0449, rel=1e-12) and w.get_base_value() == 44.9 * 1e-3


def test_choice_paths_are_values_of_the_page(spy):
    page = ParameterPage(CHOICES)
    assert page.paths() == ["length", "waist", "waist.unit", "line", "line.shown", "line.unit", "t1"]
    assert page.get_value() == {"length": 2.0, "waist": 500.0, "waist.unit": "um", "line": 44.9,
                                "line.shown": "wavelength", "line.unit": "mm", "t1": 1.0}
    # the base value, for computing: converted for a line edit with choices, the value otherwise
    assert page.get_base_value("line") == 44.9 * 1e-3 and page.get_base_value("waist") == 500.0 * 1e-6
    assert page.get_base_value("length") == 2.0
    for path in ("line.unit", "nothing"):
        with pytest.raises(KeyError):
            page.get_base_value(path)
    line = page.get_widget("line")
    assert page.get_widget("line.unit") is line and "line.unit" not in dict(page.items())

    s = spy(page.valueChanged)
    # any order: the unit of ν before the name ν, the value first; exactly the given number in the end
    page.set_value({"line.unit": "GHz", "line": 6.7, "line.shown": "frequency", "waist.unit": "mm"})
    assert len(s) == 0
    assert line.get_label_choice() == "frequency" and line.get_unit() == "GHz"
    assert line.get_value() == 6.7 and line._line_edit.text() == "6.7"
    assert page.get_base_value("line") == _C / (6.7 * 1e9)
    values = page.get_value()
    assert values["line"] == 6.7 and values["line.shown"] == "frequency" and values["line.unit"] == "GHz"
    assert values["waist"] == 0.5 and page.get_widget("waist")._line_edit.text() == "0.5"      # converted
    # no stale way back: the old 44.9 mm is forgotten, λ is now what 6.7 GHz is
    page.set_value({"line.shown": "wavelength"})
    assert page.get_value()["line"] == float("{:.15g}".format(_C / 6.7e9 / 1e-3))
    page.set_value({"line.shown": "frequency"})
    assert page.get_value() == values

    with pytest.raises(ValueError):
        page.set_value({"line.unit": "mm"})                # not a unit of the chosen name
    with pytest.raises(ValueError):
        page.set_value({"line": 0.1})                      # 0.1 GHz is λ = 3 m, above the limit of 1 m

    # user picks are reported under the choice paths, the converted number last under the widget's path
    combo = line._name_combo
    combo.setCurrentIndex(0)
    combo.activated.emit(0)
    mm = float("{:.15g}".format(_C / 6.7e9 / 1e-3))
    assert s.calls == [("line.shown", "wavelength"), ("line.unit", "mm"), ("line", mm)]
    assert page.get_value()["line"] == mm and page.get_base_value("line") == _C / (6.7 * 1e9)


@pytest.mark.parametrize("state", [
    {"line": 6.7, "line.unit": "GHz", "line.shown": "frequency", "waist": 44.9, "waist.unit": "mm"},
    {"line": 44.9, "line.unit": "mm", "line.shown": "wavelength", "waist": 0.1, "waist.unit": "um"},
    {"line": 6668.519e6, "line.unit": "Hz", "line.shown": "frequency", "waist": 1 / 3, "waist.unit": "m"},
])
def test_saved_values_reopen_exactly(state):
    """What get_value gives, written to a file and read into a fresh page, is the same again."""
    import itertools
    import json
    page = ParameterPage(CHOICES)
    page.set_value(state)
    saved = json.loads(json.dumps(page.get_value()))
    assert {k: saved[k] for k in state} == state           # the numbers as given, not converted ones
    for order in itertools.islice(itertools.permutations(saved), 0, 5040, 97):
        fresh = ParameterPage(CHOICES)
        fresh.set_value({k: saved[k] for k in order})
        assert fresh.get_value() == saved
        assert fresh.get_base_value("line") == page.get_base_value("line")


def test_choice_paths_in_tabs(spy):
    tabs = ParameterTabs({"tabs": [{"id": "a", "title": "A", "layout": CHOICES}]})
    s = spy(tabs.valueChanged)
    tabs.set_value({"waist.unit": "m"})
    assert tabs.get_value()["waist.unit"] == "m" and tabs.get_value()["waist"] == 0.0005 and len(s) == 0
    assert tabs.get_base_value("waist") == 500.0 * 1e-6 and tabs.get_base_value("t1") == 1.0
    with pytest.raises(KeyError):
        tabs.get_base_value("nothing")
    unit = tabs.get_widget("waist")._unit_combo
    unit.setCurrentIndex(1)
    unit.activated.emit(1)
    assert s.calls == [("waist.unit", "mm"), ("waist", 0.5)]
    with pytest.raises(ValueError, match="already used"):
        ParameterTabs({"tabs": [
            {"id": "a", "title": "A", "layout": CHOICES},
            {"id": "b", "title": "B", "layout": {"column": [
                {"type": "line-edit", "path": "line.unit", "label": "x", "init_val": 1.0}]}}]})


def test_choice_path_errors():
    with pytest.raises(ValueError, match="used twice"):
        ParameterPage({"column": [{"type": "line-edit", "path": "a", "unit_path": "a", "label": "a",
                                   "init_val": 1.0, "unit_choices": _LENGTHS}]})
    with pytest.raises(ValueError, match="unit_path"):
        ParameterPage({"column": [{"type": "toggle", "path": "a", "unit_path": "a.unit", "text": "A"}]})


def test_rows_with_choices_line_up(qapp):
    """Fields share their left edge; "=" follows the name; units start right after the fields."""
    page = ParameterPage(CHOICES)
    page.show()
    qapp.processEvents()
    rows = [w for _, w in page.items()]
    lefts = {w._line_edit.mapTo(page, w._line_edit.rect().topLeft()).x() for w in rows}
    rights = {w._line_edit.mapTo(page, w._line_edit.rect().topRight()).x() for w in rows}
    assert len(lefts) == 1 and len(rights) == 1
    line = page.get_widget("line")
    assert line._name_combo.geometry().right() + 1 == line._eq_label.geometry().left()
    assert line._eq_label.geometry().right() + 1 == line._line_edit.geometry().left()
    starts = [page.get_widget("length")._unit_label.geometry().left(),
              page.get_widget("waist")._unit_combo.geometry().left(), line._unit_combo.geometry().left()]
    assert max(starts) - min(starts) <= 6                  # a unit label has its own padding
    page.set_value({"line.shown": "frequency"})
    qapp.processEvents()
    assert {w._line_edit.mapTo(page, w._line_edit.rect().topLeft()).x() for w in rows} == lefts
    page.set_widget_enabled("line", False)
    assert not line._name_combo.isEnabled() and not line._unit_combo.isEnabled()
    page.close()


# ----- alignment over a whole page -----
def _sl(path, label, max_val=1.0, kind="float-slider"):
    return {"type": kind, "path": path, "label": label, "min_val": 0, "max_val": max_val}


GROUPS = {"column": [
    {"group": "Time Grid", "column": [_sl("tmax", "T_\\mathrm{maximum}", 1000.0),
                                      _sl("nt", "N_t", 100000, "int-slider")]},
    {"group": "Spatial Grid", "column": [_sl("nz", "N_z", 500, "int-slider")]},
]}


def _widths(page, paths):
    return {(page.get_widget(p)._effective_name_width(), page.get_widget(p)._effective_value_width())
            for p in paths}


def test_align_column_is_per_group():
    page = ParameterPage(GROUPS)
    assert len(_widths(page, ["tmax", "nt"])) == 1
    assert _widths(page, ["tmax"]) != _widths(page, ["nz"])


def test_align_page_lines_up_all_groups():
    page = ParameterPage(GROUPS, align="page")
    assert len(_widths(page, ["tmax", "nt", "nz"])) == 1
    page.set_widget_label("nz", "N_z\\ \\mathrm{(spatial\\ planes)}")   # the widest name now
    assert len(_widths(page, ["tmax", "nt", "nz"])) == 1
    assert page.get_widget("tmax")._effective_name_width() == page.get_widget("nz").get_name_width()


def test_align_in_tabs_default_and_per_tab():
    tabs = ParameterTabs({"align": "page", "tabs": [
        {"id": "a", "layout": GROUPS},
        {"id": "b", "align": "column", "layout": {"column": [
            {"group": "One", "column": [_sl("b1", "x_\\mathrm{long\\ name}")]},
            {"group": "Two", "column": [_sl("b2", "y")]}]}},
    ]})
    a, b = tabs.page("a"), tabs.page("b")
    assert len(_widths(a, ["tmax", "nt", "nz"])) == 1
    assert _widths(b, ["b1"]) != _widths(b, ["b2"])


def test_align_errors():
    with pytest.raises(ValueError, match="align"):
        ParameterPage(GROUPS, align="tab")
    with pytest.raises(ValueError, match="align"):
        ParameterTabs({"tabs": [{"id": "a", "align": "everything", "layout": GROUPS}]})


# ----- panel size -----
def test_hidden_tab_does_not_set_the_height():
    short = {"column": [_sl("a", "a")]}
    tall = {"column": [_sl(f"b{i}", f"b_{i}") for i in range(8)]}
    alone = ParameterTabs({"tabs": [{"id": "a", "layout": short}]}).minimumSizeHint().height()
    tabs = ParameterTabs({"tabs": [{"id": "a", "layout": short}, {"id": "b", "layout": tall}]})
    both = tabs.minimumSizeHint().height()
    assert both > alone
    tabs.set_tab_visible("b", False)
    assert tabs.minimumSizeHint().height() == alone
    tabs.set_tab_visible("b", False)                # hiding twice keeps the tab's own policy
    tabs.set_tab_visible("b", True)
    assert tabs.minimumSizeHint().height() == both
    assert tabs.page("b").sizePolicy() == tabs.page("a").sizePolicy()
