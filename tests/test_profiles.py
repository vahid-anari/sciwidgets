"""Pulse and step profile editors and their evaluators."""

import numpy as np
import pytest

from sciwidgets.panel import ParameterPage, widget_from_spec, widget_types
from sciwidgets.params import PulseProfileWidget, StepProfileWidget, evaluate_pulse, evaluate_step

_W = {"min_val": 0.0, "max_val": 10.0, "init_vals": [1.0], "min_limit": 0.0}

PULSE = {
    "x": "\\tau", "symmetric": True, "arr_length": 1, "current_idx": 0,
    "a": {"label": "\\Lambda", "html_label": "Λ", "unit": "\\Lambda_0", "min_val": -10.0,
          "max_val": 10.0, "init_vals": [0.5]},
    "x0": {"label": "\\tau_0", "html_label": "τ<sub>0</sub>", "unit": "T_0", "min_val": 0.0,
           "max_val": 300.0, "init_vals": [65.0]},
    "w": {"label": "w", "html_label": "w", "unit": "T_0", **_W, "init_vals": [10.0]},
    "wl": {"label": "w_l", "html_label": "w<sub>l</sub>", "unit": "T_0", **_W},
    "wr": {"label": "w_r", "html_label": "w<sub>r</sub>", "unit": "T_0", **_W},
    "xp": {"label": "\\tau_p", "html_label": "τ<sub>p</sub>", "unit": "T_0", "min_val": 0.0,
           "max_val": 300.0, "init_val": 50.0, "min_limit": 0.0},
    "same_a": {"label": "Use Same Λ", "checked": False},
    "same_w": {"label": "Use Same w", "checked": False},
    "same_wl": {"label": "Use Same wₗ", "checked": False},
    "same_wr": {"label": "Use Same wᵣ", "checked": False},
    "use_xp": {"label": "Use τₚ", "checked": False},
}

STEP = {k: v for k, v in PULSE.items() if k not in ("a", "same_a")}
STEP["y"] = {"label": "T_1", "html_label": "T<sub>1</sub>", "unit": "T_0", "min_val": 1.0,
             "max_val": 100.0, "init_vals": [45.0], "min_limit": 0, "min_limit_inclusive": False}


def _same(a, b):
    """Compare two values (mappings with arrays, or numbers)."""
    if isinstance(a, dict):
        assert a.keys() == b.keys()
        for k in a:
            _same(a[k], b[k])
    else:
        assert np.array_equal(np.asarray(a), np.asarray(b)), (a, b)


def _sech2(u):
    return 1.0 / np.cosh(u) ** 2


# ----- pulse -----
def test_pulse_description_and_keywords_agree():
    a = PulseProfileWidget(PULSE)
    b = PulseProfileWidget(**PULSE)
    _same(a.get_value(), b.get_value())
    v = a.get_value()
    assert v["a"].tolist() == [0.5] and v["x0"].tolist() == [65.0]
    assert v["w"].tolist() == [10.0]            # a symmetric pulse keeps its own w at the start
    assert a._x0_slider.get_unit() == "T_0"
    assert set(a.get_config()) == {"a", "x0", "w", "wl", "wr", "xp"}


def test_pulse_value_and_config_round_trip(spy):
    src = PulseProfileWidget(PULSE)
    src._arr_length_sb.setValue(3)
    src._a_slider.set_arr_values([0.1, 0.2, 0.3])
    src._symmetric_cb.setChecked(False)
    src._wl_slider.set_arr_values([1.0, 2.0, 3.0])
    src._current_idx_combo.setCurrentIndex(2)
    cfg = src.get_config()
    cfg["x0"]["max_val"] = 500.0

    dst = PulseProfileWidget(PULSE)
    s_val, s_cfg = spy(dst.valueChanged), spy(dst.configChanged)
    dst.set_value(src.get_value())
    dst.set_config(cfg)
    _same(dst.get_value(), src.get_value())
    assert dst.get_config()["x0"]["max_val"] == 500.0
    assert len(s_val) == 0 and len(s_cfg) == 0      # programmatic setters are silent


def test_pulse_partial_value_and_unknown_config_keys():
    w = PulseProfileWidget(PULSE)
    w.set_value({"symmetric": False})
    assert w.get_value()["symmetric"] is False and w.get_value()["a"].tolist() == [0.5]
    w.set_config({"xp": {"max_val": 400.0}, "not_a_key": {}})
    assert w.get_config()["xp"]["max_val"] == 400.0
    with pytest.raises(TypeError):
        w.set_value(1.0)


def test_pulse_n_change_emits_and_resizes(spy):
    w = PulseProfileWidget(PULSE)
    s = spy(w.valueChanged)
    w._arr_length_sb.setValue(4)
    v = w.get_value()
    assert v["arr_length"] == 4 and all(len(v[k]) == 4 for k in ("a", "x0", "w", "wl", "wr"))
    assert w._current_idx_combo.count() == 4 and len(s) >= 1
    w._current_idx_combo.setCurrentIndex(3)
    w._arr_length_sb.setValue(2)
    assert w.get_value()["current_idx"] == 0     # the selected index no longer exists


def test_pulse_symmetric_asymmetric():
    w = PulseProfileWidget(PULSE)
    w._symmetric_cb.setChecked(False)                # wl and wr start from w
    v = w.get_value()
    assert not v["symmetric"] and v["wl"].tolist() == [10.0] and v["wr"].tolist() == [10.0]
    assert w._w_slider.isHidden() and not w._wl_slider.isHidden()
    w._wl_slider.set_arr_values([2.0])
    w._wr_slider.set_arr_values([6.0])
    w._symmetric_cb.setChecked(True)                 # w becomes the mean of wl and wr
    assert w.get_value()["w"].tolist() == [4.0]
    assert w._wl_slider.isHidden() and not w._w_slider.isHidden()


def test_pulse_spacing_xp():
    w = PulseProfileWidget(PULSE)
    w._arr_length_sb.setValue(3)
    w._use_xp_cb.setChecked(True)
    assert w.get_value()["x0"].tolist() == [65.0, 115.0, 165.0]
    w._xp_slider.set_value(20.0)
    w._xp_slider.valueChanged.emit(20.0)              # as when the user moves the slider
    assert w.get_value()["x0"].tolist() == [65.0, 85.0, 105.0]
    w._current_idx_combo.setCurrentIndex(1)
    assert not w._x0_slider.isEnabled()              # only x0^0 is free
    w._current_idx_combo.setCurrentIndex(0)
    assert w._x0_slider.isEnabled()


def test_pulse_same_toggles():
    w = PulseProfileWidget(PULSE)
    w._arr_length_sb.setValue(3)
    w._a_slider.set_arr_values([0.1, 0.2, 0.3])
    w._same_a_cb.setChecked(True)
    assert w.get_value()["same_a"] and len(set(w.get_value()["a"].tolist())) == 1
    w._same_w_cb.setChecked(True)
    w._symmetric_cb.setChecked(False)                # same_w carries over to same_wl / same_wr
    v = w.get_value()
    assert v["same_wl"] and v["same_wr"]


def test_pulse_signals_only_on_user_actions(spy):
    w = PulseProfileWidget(PULSE)
    s = spy(w.valueChanged)
    w.set_value({"arr_length": 2, "a": [0.1, 0.2], "x0": [1.0, 2.0], "w": [1.0, 1.0],
                 "wl": [1.0, 1.0], "wr": [1.0, 1.0], "use_xp": True})
    assert len(s) == 0
    w._symmetric_cb.setChecked(False)
    assert len(s) >= 1 and s.calls[-1][0]["symmetric"] is False


def test_pulse_current_span():
    w = PulseProfileWidget(PULSE)
    assert w.get_current_span() == (65.0, 5.0, 5.0)
    w.set_value({"a": [0.0]})
    assert w.get_current_span() == (65.0, 0.0, 0.0)


# ----- step -----
def test_step_constant_mode_value_is_a_number(spy):
    w = StepProfileWidget(STEP)
    assert w.get_value() == 45.0
    assert w._x0_slider.isHidden() and w._cb_box.isHidden()
    s = spy(w.valueChanged)
    w.set_value(30.0)
    assert w.get_value() == 30.0 and len(s) == 0
    with pytest.raises(TypeError):
        w.set_value("30")


def test_step_value_and_config_round_trip(spy):
    src = StepProfileWidget(STEP)
    src.set_value({"y": [10.0, 20.0, 5.0], "x0": [0.0, 50.0, 150.0], "w": [0.0, 3.0, 8.0]})
    src._symmetric_cb.setChecked(False)
    cfg = src.get_config()
    cfg["y"]["max_val"] = 200.0
    assert set(cfg) == {"y", "x0", "w", "wl", "wr", "xp"}

    dst = StepProfileWidget(STEP)
    s_val, s_cfg = spy(dst.valueChanged), spy(dst.configChanged)
    dst.set_value(src.get_value())
    dst.set_config({**cfg, "unknown": 1})
    _same(dst.get_value(), src.get_value())
    assert dst.get_config()["y"]["max_val"] == 200.0
    assert len(s_val) == 0 and len(s_cfg) == 0


def test_step_n_follows_y_and_arrays_are_fitted():
    w = StepProfileWidget(STEP)
    w.set_value({"y": [1.0, 2.0, 3.0]})
    v = w.get_value()
    assert v["arr_length"] == 3 and all(len(v[k]) == 3 for k in ("x0", "w", "wl", "wr"))
    with pytest.raises(ValueError):
        w.set_value({"y": [1.0, 2.0], "arr_length": 3})
    w._arr_length_sb.setValue(1)
    assert isinstance(w.get_value(), float)


def test_step_spacing_and_slider_states():
    w = StepProfileWidget(STEP)
    w._arr_length_sb.setValue(4)
    w._use_xp_cb.setChecked(True)
    assert w.get_value()["x0"].tolist() == [65.0, 65.0, 115.0, 165.0]
    w._current_idx_combo.setCurrentIndex(0)
    assert not w._x0_slider.isEnabled() and not w._w_slider.isEnabled()   # level 0 has no step
    w._current_idx_combo.setCurrentIndex(1)
    assert w._x0_slider.isEnabled() and w._w_slider.isEnabled()
    w._current_idx_combo.setCurrentIndex(2)
    assert not w._x0_slider.isEnabled()


def test_step_symmetric_and_same_toggles():
    w = StepProfileWidget(STEP)
    w._arr_length_sb.setValue(3)
    w._same_w_cb.setChecked(True)
    w._symmetric_cb.setChecked(False)
    v = w.get_value()
    assert not v["symmetric"] and v["same_wl"] and v["same_wr"]
    assert not w._wl_slider.isHidden() and w._w_slider.isHidden()


def test_step_set_value_leaves_infinite_constant_without_asking(monkeypatch):
    import sciwidgets.params.profiles.step as step_mod

    def fail(*args, **kwargs):
        raise AssertionError("set_value must not ask")

    monkeypatch.setattr(step_mod, "ask_question", fail)
    w = StepProfileWidget(STEP)
    w.set_value(float("inf"))
    assert w.get_value() == float("inf")
    w.set_value({"y": [10.0, 20.0]})
    assert w.get_value()["y"].tolist() == [10.0, 20.0]


def test_step_current_span():
    w = StepProfileWidget(STEP)
    assert w.get_current_span() == (0.0, 0.0, 0.0)
    w.set_value({"y": [1.0, 2.0], "x0": [0.0, 40.0], "w": [0.0, 6.0], "current_idx": 1})
    assert w.get_current_span() == (40.0, 3.0, 3.0)


def test_values_dialog_table():
    w = StepProfileWidget(STEP)
    w.set_value({"y": [1.0, 2.0]})
    html = w._values_as_html()
    assert "T<sub>1</sub>" in html and "<b>-</b>" in html and "current" in html
    p = PulseProfileWidget(PULSE)
    p._symmetric_cb.setChecked(False)
    assert "w<sub>l</sub>" in p._values_as_html()


# ----- evaluators -----
X = np.linspace(-20.0, 300.0, 2001)


def test_evaluate_pulse_matches_formula():
    v = {"a": [0.5, -0.2], "x0": [50.0, 120.0], "w": [10.0, 4.0], "wl": [1.0, 1.0],
         "wr": [1.0, 1.0], "symmetric": True}
    ref = 0.5 * _sech2((X - 50.0) / 10.0) - 0.2 * _sech2((X - 120.0) / 4.0)
    assert np.allclose(evaluate_pulse(v, X), ref, rtol=0, atol=1e-14)

    v.update(symmetric=False, wl=[2.0, 3.0], wr=[8.0, 5.0])
    wl = np.where(X < 50.0, 2.0, 8.0)
    wr = np.where(X < 120.0, 3.0, 5.0)
    ref = 0.5 * _sech2((X - 50.0) / wl) - 0.2 * _sech2((X - 120.0) / wr)
    assert np.allclose(evaluate_pulse(v, X), ref, rtol=0, atol=1e-14)


def test_evaluate_pulse_edge_cases():
    x = np.array([0.0, 1.0, 2.0])
    v = {"a": [1.0], "x0": [1.0], "w": [0.0], "symmetric": True}
    assert evaluate_pulse(v, x).tolist() == [0.0, 1.0, 0.0]          # zero width: only at x0
    v["w"] = [np.inf]
    assert evaluate_pulse(v, x).tolist() == [1.0, 1.0, 1.0]          # infinite width: constant
    assert evaluate_pulse({}, x).tolist() == [0.0, 0.0, 0.0]
    assert evaluate_pulse(None, 3.0).shape == ()


def test_evaluate_step_matches_formula():
    v = {"y": [10.0, 20.0, 5.0], "x0": [0.0, 50.0, 150.0], "w": [0.0, 3.0, 8.0],
         "wl": [0.0, 1.0, 1.0], "wr": [0.0, 1.0, 1.0], "symmetric": True}
    ref = (10.0 + 5.0 * (1 + np.tanh((X - 50.0) / 3.0))
           - 7.5 * (1 + np.tanh((X - 150.0) / 8.0)))
    assert np.allclose(evaluate_step(v, X), ref, rtol=0, atol=1e-12)

    v.update(symmetric=False, wl=[0.0, 2.0, 4.0], wr=[0.0, 6.0, 1.0])
    w1 = np.where(X < 50.0, 2.0, 6.0)
    w2 = np.where(X < 150.0, 4.0, 1.0)
    ref = 10.0 + 5.0 * (1 + np.tanh((X - 50.0) / w1)) - 7.5 * (1 + np.tanh((X - 150.0) / w2))
    assert np.allclose(evaluate_step(v, X), ref, rtol=0, atol=1e-12)


def test_evaluate_step_constant_and_sharp():
    assert evaluate_step(45.0, X).tolist() == [45.0] * X.size
    assert np.all(evaluate_step(float("inf"), [1.0, 2.0]) == np.inf)
    sharp = {"y": [0.0, 1.0], "x0": [0.0, 1.0], "w": [0.0, 0.0], "symmetric": True}
    assert evaluate_step(sharp, [0.0, 1.0, 2.0]).tolist() == [0.0, 0.5, 1.0]
    with pytest.raises(TypeError):
        evaluate_step("1", X)


def test_evaluators_follow_the_widgets():
    p = PulseProfileWidget(PULSE)
    p._arr_length_sb.setValue(2)
    v = p.get_value()
    ref = sum(a * _sech2((X - x0) / w) for a, x0, w in zip(v["a"], v["x0"], v["w"]))
    assert np.allclose(evaluate_pulse(v, X), ref)
    s = StepProfileWidget(STEP)
    assert np.all(evaluate_step(s.get_value(), X) == 45.0)


# ----- panel -----
def test_panel_types_pulse_and_step():
    assert {"pulse", "step"} <= set(widget_types())
    p = widget_from_spec({"type": "pulse", **PULSE})
    s = widget_from_spec({"type": "step", **STEP})
    assert isinstance(p, PulseProfileWidget) and isinstance(s, StepProfileWidget)


def test_panel_page_with_profile_templates(spy):
    page = ParameterPage(
        {"column": [
            {"template": "pulse", "path": "pump", "f": "\\Lambda_n", "a": {"max_val": 1.0}},
            {"template": "step", "path": "t2", "f": "T_2",
             "y": {"label": "T_2", "init_vals": [8.0]}},
        ]},
        templates={"pulse": {"type": "pulse", **PULSE}, "step": {"type": "step", **STEP}},
        defaults={"show_range": False},
    )
    values = page.get_value()
    assert values["t2"] == 8.0 and values["pump"]["a"].tolist() == [0.5]
    assert page.get_config()["pump"]["a"]["max_val"] == 1.0
    s = spy(page.valueChanged)
    page.set_value({"t2": 9.0})
    assert page.get_value()["t2"] == 9.0 and len(s) == 0
    page.get_widget("t2")._arr_length_sb.setValue(2)
    assert s.calls and s.calls[-1][0] == "t2"


def test_show_formula_off_leaves_out_the_formula_box(qapp):
    from sciwidgets.params.profiles import PulseProfileWidget, StepProfileWidget
    for cls in (PulseProfileWidget, StepProfileWidget):
        on, off = cls(), cls(show_formula=False)
        assert off._f1.parentWidget().isHidden() and not on._f1.parentWidget().isHidden()
        assert "w_l" in off._symmetric_cb.toolTip() and on._symmetric_cb.toolTip() == ""


# ----- size before the first show -----
def _states():
    def asym(w):
        w._symmetric_cb.setChecked(False)

    def steps(w):
        w.set_value({"y": [10.0, 20.0, 5.0], "x0": [0.0, 50.0, 150.0], "w": [0.0, 3.0, 8.0]})

    return [(StepProfileWidget, STEP, []), (StepProfileWidget, STEP, [steps]),
            (StepProfileWidget, STEP, [steps, asym]), (PulseProfileWidget, PULSE, []),
            (PulseProfileWidget, PULSE, [asym])]


@pytest.mark.parametrize("cls, spec, actions", _states())
def test_size_hint_before_the_first_show(cls, spec, actions):
    """An editor never shown has the minimum size of what it shows (was ~140 px too tall in constant mode)."""
    from PySide6.QtCore import QCoreApplication, QEvent

    def make():
        w = cls(spec)
        for act in actions:
            act(w)
        return w

    hidden = make().minimumSizeHint()
    shown = make()
    shown.show()
    QCoreApplication.processEvents()
    assert hidden == shown.minimumSizeHint()
    shown.close()
    shown.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)


def test_profile_slider_plain_from():
    spec = dict(PULSE, x0=dict(PULSE["x0"], plain_from=0.001, init_vals=[0.25]))
    w = PulseProfileWidget(spec)
    assert w._x0_slider.get_plain_from() == 0.001
    assert w._x0_slider._value_label.text() == "0.250"
    assert w._w_slider.get_plain_from() is None
