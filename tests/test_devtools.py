"""sciwidgets.devtools: the player's actions, the file names, and taking pictures in one process."""

import subprocess
import sys
import time

from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

from sciwidgets.devtools import Gif, Player, Shot, _batches, _file
from sciwidgets.params import FloatSlider


def play(app, win, script, record=False):
    finished = []
    player = Player(app, win, record=record)
    player.run(script, lambda: finished.append(True))
    end = time.time() + 20
    while not finished and time.time() < end:
        app.processEvents()
        time.sleep(0.01)
    assert finished
    return player


def test_drag_slider_and_record(qapp):
    win = QMainWindow()
    box = QWidget()
    slider = FloatSlider(label="a", min_val=0.0, max_val=10.0, init_val=2.0, val_fmt="{:.1f}")
    QVBoxLayout(box).addWidget(slider)
    win.setCentralWidget(box)
    win.resize(500, 120)
    win.show()
    seen = []
    slider.valueChanged.connect(seen.append)

    def script(p):
        yield from p.drag_slider(slider, 8.0, 0.3)

    player = play(qapp, win, script, record=True)
    assert abs(slider.get_value() - 8.0) < 0.6 and seen       # moved like a user, signal sent
    assert len(player.frames) > 3                              # frames were recorded
    win.close()


def test_file_names():
    assert _file("plot", Shot("x")) == "plot.png"
    assert _file("plot", Shot("x"), dark=True) == "plot_dark.png"
    assert _file("plot", Shot("x", file="plot_demo.png"), dark=True) == "plot_demo_dark.png"
    assert _file("tour", Gif("x", lambda p: None)) == "tour.gif"


def test_gif_keeps_the_colours_of_late_frames(qapp, tmp_path):
    """Light frames, then dark frames with a red mark: the red stays red (one palette for all frames)."""
    from PIL import Image
    from PySide6.QtGui import QColor, QImage
    from sciwidgets.devtools import save_gif

    def frame(background, mark=None):
        image = QImage(120, 80, QImage.Format_RGB32)
        image.fill(QColor(background))
        if mark:
            for x in range(40, 80):
                for y in range(30, 50):
                    image.setPixelColor(x, y, QColor(mark))
        return image

    frames = [frame("#f0f0f0", "#202020")] * 12 + [frame("#1e1e1e", "#ec6a5a")] * 12
    out = tmp_path / "anim.gif"
    save_gif(frames, out, 120)
    with Image.open(out) as gif:
        gif.seek(gif.n_frames - 1)
        r, g, b = gif.convert("RGB").getpixel((60, 40))
    assert abs(r - 0xec) < 12 and abs(g - 0x6a) < 12 and abs(b - 0x5a) < 12


# ----- one process for several pictures -----
TOOL = '''
from pathlib import Path
from sciwidgets.devtools import Shot, main
import sciwidgets.devtools as devtools

devtools.CHILD_TIMEOUT = 60
STARTS = Path(__file__).with_name("starts.txt")

def app():
    from PySide6.QtWidgets import QApplication, QInputDialog, QLineEdit, QMainWindow
    with open(STARTS, "a") as f:
        f.write("x")
    a = QApplication([])
    a.setCursorFlashTime(0)
    w = QMainWindow()
    w.edit = QLineEdit("start")
    w.setCentralWidget(w.edit)
    w.ask = lambda: QInputDialog.getText(w, "Ask", "name")
    w.resize(300, 120)
    w.show()
    return a.exec()

def messy(p):
    from PySide6.QtCore import QTimer
    p.win.edit.setText("typed")
    p.win.resize(420, 200)
    QTimer.singleShot(0, p.win.ask)
    yield 0.4

def second_start_only(p):
    yield 0.05
    if len(STARTS.read_text()) < 2:
        raise ValueError("not in this process")

def reset(p):
    p.win.edit.setText("start")
    yield 0.05

SHOTS = {"first": Shot(app), "messy": Shot(app, messy), "after": Shot(app),
         "retried": Shot(app, second_start_only), "last": Shot(app)}
if __name__ == "__main__":
    raise SystemExit(main(SHOTS, reset=reset))
'''


def take(folder, *args):
    """Run the tool; returns its progress lines and how often the app was started."""
    folder.mkdir()
    (folder / "tool.py").write_text(TOOL, encoding="utf-8")
    result = subprocess.run([sys.executable, str(folder / "tool.py"), "--out-dir", str(folder), *args],
                            capture_output=True, encoding="utf-8", timeout=200)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout, len((folder / "starts.txt").read_text())


def test_pictures_in_one_process(tmp_path):
    """The app starts once; a dialog, a text and a size left by one picture do not show in the next."""
    from PIL import Image, ImageChops
    text, starts = take(tmp_path / "one", "first", "messy", "after")
    assert starts == 1
    assert "[1/3] first ... done, " in text and "[3/3] after ... done, " in text
    fresh_text, fresh_starts = take(tmp_path / "fresh", "first", "messy", "after", "--fresh")
    assert fresh_starts == 3 and "[3/3] after ... done, " in fresh_text
    for name in ("first", "messy", "after"):
        with Image.open(tmp_path / "one" / f"{name}.png") as a, Image.open(tmp_path / "fresh" / f"{name}.png") as b:
            assert a.size == b.size
            assert ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is None, name


def test_failed_picture_is_taken_again_in_a_new_process(tmp_path):
    text, starts = take(tmp_path / "one", "first", "retried", "last")
    assert "[2/3] retried ... failed; again in a new process ... done, " in text
    assert "[3/3] last ... done, " in text
    assert starts == 3      # the first process, the second try, and one for the rest


def test_batches():
    items = {"a": Shot("x"), "g": Gif("x", lambda p: None), "b": Shot("y"), "c": Shot("x"),
             "d": Shot("x", both=True), "e": Shot("x", fresh=True), "f": Shot("y")}
    assert _batches(list(items), items, True) == [["a", "c"], ["g"], ["b", "f"], ["d"], ["e"]]
    assert _batches(list(items), items, False) == [[n] for n in items]
