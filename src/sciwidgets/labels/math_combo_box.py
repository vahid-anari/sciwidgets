"""Combo box whose items are math text, rendered like :class:`MathLabel`."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any, List, Optional, Sequence, Tuple

from PySide6.QtCore import QByteArray, QEvent, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QComboBox, QSizePolicy, QStyle, QStyleOptionComboBox, QWidget

from . import math_label as _ml
from .math_label import math_text_metrics, render_math_svg

Rgba = Tuple[float, float, float, float]
Item = Tuple[str, Any]

_SIDE_MARGIN = 1
"""Pixels left and right of an item's picture, for ink that overhangs its box (italics)."""
_ICON_TEXT_GAP = 4
"""Room Qt keeps after an item's icon for its (here empty) text."""
_DPR_CHANGE = getattr(QEvent, "DevicePixelRatioChange", None)
"""Sent when a widget moves to a screen with another pixel ratio (Qt 6.6 and later)."""
_BASELINE_SHIFT = 1.0
"""Pixels the items stand lower than the line-box middle asks for, to stand on the
baseline of the number in a line edit beside the box (measured, both engines)."""
_FIELD_FRAME = 4
"""Height the style's frame takes from a combo box around its field (top plus bottom)."""


@lru_cache(maxsize=4096)
def _item_size(text: str, font_size: float, use_tex: bool) -> Tuple[float, float, float, float]:
    """Return ``(width, height, ascent, descent)`` of an item's picture, in points.

    Width and height are those of the unpadded SVG (its view box); the color
    does not change them, so the picture is taken in opaque black.
    """
    renderer = QSvgRenderer(QByteArray(render_math_svg(text, font_size, 0.0, (0.0, 0.0, 0.0, 1.0), use_tex)))
    box = renderer.viewBoxF()
    ascent, descent, _ = math_text_metrics(text, font_size, use_tex)
    return box.width(), box.height(), ascent, descent


@lru_cache(maxsize=2048)
def _item_pixmap(text: str, font_size: float, color: Rgba, use_tex: bool, dpr: float,
                 width: int, height: int, baseline_y: int) -> QPixmap:
    """Return an item drawn on a transparent ``width`` x ``height`` canvas (cached).

    The text starts at the left and stands on the line ``baseline_y`` pixels
    below the top, so the items of one combo box share a baseline. The pixmap
    has ``dpr`` device pixels per pixel.
    """
    svg = render_math_svg(text, font_size, 0.0, color, use_tex)
    renderer = QSvgRenderer(QByteArray(svg))
    box = renderer.viewBoxF()
    _, _, baseline = math_text_metrics(text, font_size, use_tex)

    pixmap = QPixmap(max(1, round(width * dpr)), max(1, round(height * dpr)))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    # one SVG point is one pixel, as in MathLabel
    renderer.render(painter, QRectF(_SIDE_MARGIN, baseline_y - (box.height() - baseline),
                                    box.width(), box.height()))
    painter.end()
    return pixmap


class MathComboBox(QComboBox):
    """Combo box whose items are math text (LaTeX), e.g. a choice of units.

    Qt's combo boxes draw plain text only, so every item is rendered by the
    engine of :class:`MathLabel` (LaTeX when enabled, otherwise mathtext) into
    a picture and shown as the item's icon, with empty text, in the closed
    box and in its list. Each item has a key (its user data), by default its
    LaTeX text; the selection is read and set by key.

    Notes:
        - The items share a baseline and start at the left; the box is as
          narrow as its widest item allows and as tall as an ordinary combo
          box (taller only if an item does not fit).
        - Pictures are cached per text, color, size and device pixel ratio;
          nothing is rendered twice, also not by another combo box.
        - The text takes the palette's ``WindowText`` color, like a
          ``MathLabel``, and is rendered again when the palette changes
          (light or dark mode). A disabled box shows its items in the
          palette's disabled text color; the highlighted item of the list
          takes ``HighlightedText``.

    Signals:
        currentKeyChanged (object): The user picked another item; sends its
            key. Not emitted by ``set_current_key`` or ``set_items``.
    """

    currentKeyChanged = Signal(object)

    def __init__(
            self,
            items: Sequence[str | Tuple[str, Any]] = (),
            font_size: float = 18.0,
            use_tex: bool = True,
            parent: Optional[QWidget] = None,
    ) -> None:
        """Initialize the combo box.

        Args:
            items: The items: LaTeX math text without ``$`` (as for
                ``MathLabel``), or ``(text, key)`` pairs. A key may be any
                value that compares with ``==``; without one the text is the
                key. Keys must be unique.
            font_size: Font size in points; the default is that of the
                parameter widgets' names, so "[λ ▾] =" looks like "λ =".
            use_tex: Allow external LaTeX, as for ``MathLabel``.
            parent: Parent widget.
        """
        super().__init__(parent)
        self._font_size = float(font_size)
        self._use_tex = _ml.latex_enabled() and use_tex
        self._items: List[Item] = []
        self._colors: Optional[Tuple[Rgba, Rgba, Rgba]] = None
        self._dpr = 0.0
        self._color_check_pending = False
        self._last_key: Any = None

        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.activated.connect(self._on_activated)
        if items:
            self.set_items(items)

    # ---------- Public API ----------
    def items(self) -> List[Item]:
        """Return the items as ``(text, key)`` pairs, in order."""
        return list(self._items)

    def keys(self) -> List[Any]:
        """Return the keys of the items, in order."""
        return [key for _, key in self._items]

    def set_items(self, items: Sequence[str | Tuple[str, Any]], current: Any = None) -> None:
        """Replace the items without emitting ``currentKeyChanged``.

        The current key is kept when an item still has it; otherwise the item
        with key ``current`` is selected, or the first one when ``current`` is
        not given or not among the keys.

        Args:
            items: New items, as for the constructor.
            current: Key to select when the old one is gone.

        Raises:
            ValueError: If two items have the same key.
        """
        new: List[Item] = []
        for item in items:
            text, key = (item, item) if isinstance(item, str) else (str(item[0]), item[1])
            if any(key == k for _, k in new):
                raise ValueError(f"key {key!r} is used twice")
            new.append((text, key))

        old = self.current_key()
        blocked = self.blockSignals(True)
        try:
            self.clear()
            self._items = new
            for text, key in new:
                self.addItem(QIcon(), "", key)
                self.setItemData(self.count() - 1, text, Qt.AccessibleTextRole)
            keys = [k for _, k in new]
            for wanted in (old, current):
                if wanted is not None and wanted in keys:
                    self.setCurrentIndex(keys.index(wanted))
                    break
            else:
                self.setCurrentIndex(0 if new else -1)
        finally:
            self.blockSignals(blocked)
        self._last_key = self.current_key()
        self._render_items(force=True)

    def current_key(self) -> Any:
        """Return the key of the selected item (``None`` without items)."""
        index = self.currentIndex()
        return self._items[index][1] if 0 <= index < len(self._items) else None

    def set_current_key(self, key: Any) -> None:
        """Select the item with a key, without emitting ``currentKeyChanged``.

        Raises:
            ValueError: If no item has this key.
        """
        keys = self.keys()
        if key not in keys:
            raise ValueError(f"no item with key {key!r}; keys: {keys}")
        blocked = self.blockSignals(True)
        try:
            self.setCurrentIndex(keys.index(key))
        finally:
            self.blockSignals(blocked)
        self._last_key = key

    # ---------- Internal helpers ----------
    def _on_activated(self, _index: int) -> None:
        """Emit the key after the user picks a different item."""
        key = self.current_key()
        if key != self._last_key:
            self._last_key = key
            self.currentKeyChanged.emit(key)

    def _current_colors(self) -> Tuple[Rgba, Rgba, Rgba]:
        """Return the text colors of the normal, disabled and highlighted states."""
        pal = self.palette()
        return (
            QColor(pal.color(QPalette.Active, QPalette.WindowText)).getRgbF(),
            QColor(pal.color(QPalette.Disabled, QPalette.WindowText)).getRgbF(),
            QColor(pal.color(QPalette.Active, QPalette.HighlightedText)).getRgbF(),
        )

    def _render_items(self, force: bool = False) -> None:
        """Give every item its icon, if colors or pixel ratio changed (or with ``force``)."""
        colors, dpr = self._current_colors(), float(self.devicePixelRatioF())
        if not force and colors == self._colors and dpr == self._dpr:
            return
        self._colors, self._dpr = colors, dpr
        if not self._items:
            return

        texts = [f"${text}$" for text, _ in self._items]
        width, height, baseline_y = self._canvas(texts)

        normal, disabled, selected = colors
        for i, t in enumerate(texts):
            icon = QIcon()
            for color, mode in ((normal, QIcon.Normal), (disabled, QIcon.Disabled), (selected, QIcon.Selected)):
                pixmap = _item_pixmap(t, self._font_size, color, self._use_tex, dpr, width, height, baseline_y)
                icon.addPixmap(pixmap, mode, QIcon.Off)
            self.setItemIcon(i, icon)

        size = QSize(width, height)
        if size != self.iconSize():
            self.setIconSize(size)
        self.updateGeometry()
        self.update()

    def _canvas(self, texts: Sequence[str]) -> Tuple[int, int, int]:
        """Return the width, the height and the baseline (from the top) of the pictures of some items."""
        self.ensurePolished()
        sizes = [_item_size(t, self._font_size, self._use_tex) for t in texts]
        ascent = max(max(s[2] for s in sizes), 0.0)
        descent = max(max(s[3] for s in sizes), 0.0)
        width = math.ceil(max(s[0] for s in sizes)) + 2 * _SIDE_MARGIN
        # A MathLabel beside the box ("=") is centered on its line box ("lp"), whose
        # middle is `center` above the baseline. The canvas keeps that middle at its
        # own, as far as an ordinary combo box has the room; the ink always fits.
        line_ascent, line_descent, _ = math_text_metrics("$lp$", self._font_size, self._use_tex)
        center = (line_ascent - line_descent) / 2.0 + _BASELINE_SHIFT
        ink = math.ceil(ascent) + math.ceil(descent)
        room = max(self.fontMetrics().height(), 14) + 4
        height = max(1, ink, min(math.ceil(2.0 * max(ascent - center, descent + center)), room))
        baseline_y = round(height / 2.0 + center)
        baseline_y = max(math.ceil(ascent), min(baseline_y, height - math.ceil(descent)))
        return width, height, baseline_y

    def _hint_for_icon(self, icon: QSize) -> QSize:
        """Return the size of the box for a given size of its pictures."""
        self.ensurePolished()
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        contents = QSize(icon.width() + _ICON_TEXT_GAP, max(self.fontMetrics().height(), 14) + 2)
        size = self.style().sizeFromContents(QStyle.CT_ComboBox, opt, contents, self)
        return QSize(size.width(), max(size.height(), icon.height() + _FIELD_FRAME))

    def width_for_items(self, items: Sequence[str | Tuple[str, Any]]) -> int:
        """Return the width this box would have with other items.

        For keeping room (``setMinimumWidth``) for item lists shown in turn,
        so that the box does not change its width with them.

        Args:
            items: Items as for ``set_items``.
        """
        texts = [f"${item if isinstance(item, str) else item[0]}$" for item in items]
        if not texts:
            return self._hint_for_icon(QSize(0, 0)).width()
        width, height, _ = self._canvas(texts)
        return self._hint_for_icon(QSize(width, height)).width()

    def _check_colors(self) -> None:
        """Render again if a text color changed since the last rendering."""
        self._color_check_pending = False
        self._render_items()

    # ---------- QWidget overrides ----------
    def changeEvent(self, event) -> None:
        """Follow the palette (light or dark mode) and the screen's pixel ratio.

        A palette change renders the items again only when a text color really
        changed, and from the event loop, as ``MathLabel`` does.
        """
        super().changeEvent(event)
        if event.type() == QEvent.PaletteChange and self._items and not self._color_check_pending:
            self._color_check_pending = True
            QTimer.singleShot(0, self, self._check_colors)
        elif event.type() in (QEvent.FontChange, QEvent.StyleChange):
            self.updateGeometry()

    def event(self, event) -> bool:
        """Render sharp pictures again when the widget moves to a screen with another pixel ratio."""
        if event.type() == _DPR_CHANGE and self._items:
            self._render_items()
        return super().event(event)

    def showEvent(self, event) -> None:
        """Check colors and pixel ratio once the widget is on a screen."""
        self._render_items()
        super().showEvent(event)

    def sizeHint(self) -> QSize:
        """Return the smallest size that shows the widest and tallest item in full.

        The height is that of an ordinary combo box in the same font, unless
        an item is too tall for it.
        """
        hint = self._hint_for_icon(self.iconSize() if self._items else QSize(0, 0))
        return QSize(max(hint.width(), self.minimumWidth()), hint.height())

    def minimumSizeHint(self) -> QSize:
        """Return the size hint: the box never cuts its items."""
        return self.sizeHint()
