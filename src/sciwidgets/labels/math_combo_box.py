"""Combo box whose items are math text, rendered like :class:`MathLabel`."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any, List, Optional, Sequence, Tuple

from PySide6.QtCore import QByteArray, QEvent, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QComboBox, QSizePolicy, QStyle, QStyleOptionComboBox,
                               QStyleOptionViewItem, QStyledItemDelegate, QStylePainter, QWidget)

from . import math_label as _ml
from .math_label import math_text_metrics, render_math_svg

Rgba = Tuple[float, float, float, float]
Item = Tuple[str, Any]

_SIDE_MARGIN = 1
"""Pixels left and right of an item's text, for ink that overhangs its box (italics)."""
_LABEL_GAP = 4
"""Room around an item, half on each side, as Qt keeps around an icon (sizes and positions as with icons)."""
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
    box = _item_renderer(text, font_size, (0.0, 0.0, 0.0, 1.0), use_tex).viewBoxF()
    ascent, descent, _ = math_text_metrics(text, font_size, use_tex)
    return box.width(), box.height(), ascent, descent


@lru_cache(maxsize=2048)
def _item_renderer(text: str, font_size: float, color: Rgba, use_tex: bool) -> QSvgRenderer:
    """Return a renderer of an item's SVG (cached per text, size, color and engine).

    The SVG comes from :func:`render_math_svg` without padding; it is painted
    as a vector at paint time, as :class:`MathLabel` paints its text, so it is
    as sharp as the screen and the zoom allow. No pixmap is made.
    """
    return QSvgRenderer(QByteArray(render_math_svg(text, font_size, 0.0, color, use_tex)))


class _MathItemDelegate(QStyledItemDelegate):
    """Draws the rows of a :class:`MathComboBox`'s list: the style's row with no text, then the item's SVG."""

    def __init__(self, combo: "MathComboBox") -> None:
        super().__init__(combo)
        self._combo = combo

    def _option(self, option: QStyleOptionViewItem, index) -> QStyleOptionViewItem:
        """Return the style option of a row, with no text and no icon."""
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.text = ""
        opt.icon = QIcon()
        opt.features &= ~QStyleOptionViewItem.HasDecoration
        return opt

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        """Let the style draw the row (background, selection) and paint the item on it."""
        opt = self._option(option, index)
        widget = opt.widget
        style = widget.style() if widget is not None else QApplication.style()
        style.drawControl(QStyle.CE_ItemViewItem, opt, painter, widget)
        rect = style.subElementRect(QStyle.SE_ItemViewItemText, opt, widget)
        if not rect.isValid():
            rect = opt.rect
        # the margins the style keeps around a row's text (QCommonStyle's CE_ItemViewItem)
        margin = style.pixelMetric(QStyle.PM_FocusFrameHMargin, None, widget) + 1
        rect = rect.adjusted(margin, 0, -margin, 0)
        if not opt.state & QStyle.State_Enabled:
            state = "disabled"
        elif opt.state & QStyle.State_Selected:
            state = "selected"
        else:
            state = "normal"
        self._combo._paint_item(painter, index.row(), rect, state, "list")

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        """Return a row's size: room for the widest and tallest item.

        A row is at least as tall as the style's row and as an ordinary
        combo box in the same font, so the list is as easy to click as before.
        """
        base = super().sizeHint(self._option(option, index), index)
        width, height, _ = self._combo._layout()
        widget = option.widget
        style = widget.style() if widget is not None else QApplication.style()
        margin = 2 * (style.pixelMetric(QStyle.PM_FocusFrameHMargin, None, widget) + 1)
        ordinary = self._combo._hint_for_slot(0, 0).height()
        return QSize(max(base.width(), width + _LABEL_GAP + margin),
                     max(base.height(), height + 2, ordinary))


class MathComboBox(QComboBox):
    """Combo box whose items are math text (LaTeX), e.g. a choice of units.

    Qt's combo boxes draw plain text only, so every item is rendered by the
    engine of :class:`MathLabel` (LaTeX when enabled, otherwise mathtext) to
    SVG, and painted as a vector at paint time, as ``MathLabel`` paints: in
    the closed box (``paintEvent``: the style draws the frame and the arrow,
    the item goes into the style's edit field) and in its list (an item
    delegate: the style draws the row and the selection). Items have empty
    text and no icon, so the text is exactly as sharp as a ``MathLabel``'s
    on any screen and zoom. Each item has a key (its user data), by default
    its LaTeX text; the selection is read and set by key.

    Notes:
        - The items share a baseline and start at the left; the box is as
          narrow as its widest item allows and as tall as an ordinary combo
          box (taller only if an item does not fit).
        - The SVG renderers are cached per text, color, size and engine;
          nothing is rendered twice, also not by another combo box. No
          pixmaps are made, so nothing depends on the device pixel ratio.
        - The text takes the colors Qt gives a combo box's own text, chosen
          when painting, so it follows light and dark mode: the box's
          ``ButtonText``, the list rows' ``Text`` and the highlighted row's
          ``HighlightedText``; disabled, the palette's disabled color of the
          same role. The normal and highlighted colors are made opaque: macOS
          gives text colors 85 % opacity, which makes thin math strokes look
          grey beside a ``MathLabel`` (whose palette there is opaque).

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
        self._last_key: Any = None
        # kept here as well: Qt does not own a delegate set with setItemDelegate
        self._delegate = _MathItemDelegate(self)
        self.setItemDelegate(self._delegate)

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
                self.addItem("", key)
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
        self.updateGeometry()
        self.update()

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

    def _current_colors(self, place: str = "box") -> Tuple[Rgba, Rgba, Rgba]:
        """Return the text colors of the normal, disabled and highlighted states.

        Args:
            place: ``"box"`` (the closed box: ``ButtonText``, as Qt draws a combo
                box's label) or ``"list"`` (the popup's rows: ``Text``, as an item
                view draws its rows).
        """
        if place == "list":
            pal, role = self.view().palette(), QPalette.Text
        else:
            pal, role = self.palette(), QPalette.ButtonText
        def opaque(color: QColor) -> Rgba:
            # macOS gives text colors 85 % opacity (its label color); the thin strokes of
            # math text then look grey beside a MathLabel, whose palette is opaque
            color = QColor(color)
            color.setAlphaF(1.0)
            return color.getRgbF()

        return (
            opaque(pal.color(QPalette.Active, role)),
            QColor(pal.color(QPalette.Disabled, role)).getRgbF(),
            opaque(pal.color(QPalette.Active, QPalette.HighlightedText)),
        )

    def _layout(self) -> Tuple[int, int, int]:
        """Return the width, the height and the baseline (from the top) of the items' slot.

        ``(0, 0, 0)`` without items.
        """
        if not self._items:
            return 0, 0, 0
        return self._canvas([f"${text}$" for text, _ in self._items])

    def _paint_item(self, painter: QPainter, index: int, rect: QRect, state: str,
                    place: str = "box") -> None:
        """Paint an item as vector SVG at the left of ``rect``, vertically centered.

        The item's slot (see ``_layout``) is placed as Qt places an icon of
        that size; the text stands on the slot's baseline.

        Args:
            painter: Painter of the box or of the list.
            index: Row of the item.
            rect: The style's room for the item's text.
            state: ``"normal"``, ``"disabled"`` or ``"selected"`` (its color).
            place: ``"box"`` or ``"list"``: whose colors (see ``_current_colors``).
        """
        if not 0 <= index < len(self._items):
            return
        width, height, baseline_y = self._layout()
        normal, disabled, selected = self._current_colors(place)
        color = {"normal": normal, "disabled": disabled, "selected": selected}[state]
        text = f"${self._items[index][0]}$"
        renderer = _item_renderer(text, self._font_size, color, self._use_tex)
        box = renderer.viewBoxF()
        _, _, baseline = math_text_metrics(text, self._font_size, self._use_tex)

        slot = QStyle.alignedRect(self.layoutDirection(), Qt.AlignLeft | Qt.AlignVCenter,
                                  QSize(width + _LABEL_GAP, rect.height()), rect)
        left = slot.left() + _LABEL_GAP // 2
        top = slot.top() + (slot.height() - height) // 2
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        # one SVG point is one pixel, as in MathLabel
        renderer.render(painter, QRectF(left + _SIDE_MARGIN, top + baseline_y - (box.height() - baseline),
                                        box.width(), box.height()))
        painter.restore()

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

    def _hint_for_slot(self, width: int, height: int) -> QSize:
        """Return the size of the box for a given size of its items' slot."""
        self.ensurePolished()
        opt = self._style_option()
        contents = QSize(width + _LABEL_GAP, max(self.fontMetrics().height(), 14) + 2)
        size = self.style().sizeFromContents(QStyle.CT_ComboBox, opt, contents, self)
        return QSize(size.width(), max(size.height(), height + _FIELD_FRAME))

    def _style_option(self) -> QStyleOptionComboBox:
        """Return the box's style option with no text and no icon (the style draws no label)."""
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        opt.currentText = ""
        opt.currentIcon = QIcon()
        return opt

    def width_for_items(self, items: Sequence[str | Tuple[str, Any]]) -> int:
        """Return the width this box would have with other items.

        For keeping room (``setMinimumWidth``) for item lists shown in turn,
        so that the box does not change its width with them.

        Args:
            items: Items as for ``set_items``.
        """
        texts = [f"${item if isinstance(item, str) else item[0]}$" for item in items]
        if not texts:
            return self._hint_for_slot(0, 0).width()
        width, height, _ = self._canvas(texts)
        return self._hint_for_slot(width, height).width()

    # ---------- QWidget overrides ----------
    def changeEvent(self, event) -> None:
        """Follow the palette (light or dark mode), the font and the style.

        The colors are chosen when painting, so a palette change only paints
        again; nothing is rendered.
        """
        super().changeEvent(event)
        if event.type() in (QEvent.PaletteChange, QEvent.EnabledChange):
            self.update()
        elif event.type() in (QEvent.FontChange, QEvent.StyleChange):
            self.updateGeometry()
            self.update()

    def paintEvent(self, event) -> None:
        """Let the style draw the box with no label, then paint the current item in its edit field."""
        painter = QStylePainter(self)
        try:
            painter.setPen(self.palette().color(QPalette.Text))
            opt = self._style_option()
            painter.drawComplexControl(QStyle.CC_ComboBox, opt)
            painter.drawControl(QStyle.CE_ComboBoxLabel, opt)
            field = self.style().subControlRect(QStyle.CC_ComboBox, opt, QStyle.SC_ComboBoxEditField, self)
            self._paint_item(painter, self.currentIndex(), field, "normal" if self.isEnabled() else "disabled")
        finally:
            painter.end()   # at once, not when Python frees the painter

    def sizeHint(self) -> QSize:
        """Return the smallest size that shows the widest and tallest item in full.

        The height is that of an ordinary combo box in the same font, unless
        an item is too tall for it.
        """
        width, height, _ = self._layout()
        hint = self._hint_for_slot(width, height)
        return QSize(max(hint.width(), self.minimumWidth()), hint.height())

    def minimumSizeHint(self) -> QSize:
        """Return the size hint: the box never cuts its items."""
        return self.sizeHint()
