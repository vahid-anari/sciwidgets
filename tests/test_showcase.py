"""The showcase window (``python -m sciwidgets``) builds and follows its panel."""

import numpy as np

from sciwidgets.__main__ import Showcase


def test_showcase_follows_the_panel(qapp):
    win = Showcase(qapp)
    canvas = win.canvas
    win.panel.set_value({"pulse.a": 3.0, "display.unit": "mJy"})
    win.update_plot()
    model = canvas.line("model").get_ydata()
    assert np.isclose(model.max(), 1000 * (3.0 + 2.0), rtol=1e-3)     # in mJy now
    win.panel.set_value({"display.window": {"range": (10.0, 20.0)}})
    win.update_plot()
    assert tuple(canvas.get_marker("window")) == (10.0, 20.0)
    win.on_menu("File", "reset", False)
    assert win.panel.get_value()["pulse.a"] == 1.0
    win.close()


def test_params_demo_choice_rows(qapp):
    """The rows of ``python -m sciwidgets.params`` whose name and unit are chosen from combo boxes."""
    from sciwidgets.params.__main__ import choice_widgets
    length, radius, line, decay = choice_widgets()
    assert length.get_unit() is None and radius.get_unit() == "um" and radius.get_value() == 540.0
    assert np.isclose(radius.get_base_value(), 5.4e-4)
    assert line.label_choice_keys() == ["wavelength", "frequency"] and line.get_unit() == "mm"
    line.set_label_choice("frequency")
    line.set_unit("GHz")
    assert np.isclose(line.get_value(), 299792458.0 / 0.0449 / 1e9) and np.isclose(line.get_base_value(), 0.0449)
    decay.set_label_choice("einstein_a")
    assert decay.get_unit() == "1/s" and np.isclose(decay.get_value(), 1 / (20 * 3.15576e7))
    line.set_label_choice("wavelength")
    decay.set_label_choice("lifetime")
    assert (line.get_value(), decay.get_value()) == (44.9, 20.0)
