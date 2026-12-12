"""Evaluate the profiles that the pulse and step editors describe (numpy only)."""

from __future__ import annotations

import numbers
from typing import Any, Mapping, Optional, Union

import numpy as np

__all__ = ["evaluate_pulse", "evaluate_step"]


def _arr(value: Mapping[str, Any], key: str) -> np.ndarray:
    """Return ``value[key]`` as a 1-D float array."""
    return np.atleast_1d(np.asarray(value[key], dtype=float))


def _width(dx: np.ndarray, symmetric: bool, w: float, wl: float, wr: float) -> np.ndarray:
    """Return the width at each ``dx = x - x0``: ``w``, or ``wl`` left and ``wr`` right of the centre."""
    if symmetric:
        return np.full(dx.shape, w)
    return np.where(dx < 0.0, wl, wr)


def _ratio(dx: np.ndarray, width: np.ndarray, regular: np.ndarray) -> np.ndarray:
    """Return ``dx / width`` where ``regular`` (finite, non-zero width), 0 elsewhere."""
    out = np.zeros(dx.shape)
    np.divide(dx, width, out=out, where=regular)
    return out


def evaluate_pulse(value: Optional[Mapping[str, Any]], x: Any) -> np.ndarray:
    """Return the sum of sech² pulses that a ``PulseProfileWidget`` value describes.

    ``f(x) = sum_i a^i sech²((x - x0^i) / w^i)``, with ``w^i`` the width
    ``w`` (``value["symmetric"]`` true) or ``wl`` left and ``wr`` right of
    ``x0^i``. A zero width gives ``a^i`` only at ``x = x0^i``; an infinite
    width gives the constant ``a^i``.

    Args:
        value: The widget's value (``a``, ``x0``, ``w``, ``wl``, ``wr``,
            ``symmetric``; other keys are ignored). ``None`` or an empty
            mapping gives zeros.
        x: Coordinates (a number or an array of any shape).

    Returns:
        The profile, a float array of the shape of ``x``.
    """
    x = np.asarray(x, dtype=float)
    y = np.zeros(x.shape)
    if not value:
        return y
    symmetric = bool(value.get("symmetric", True))
    a = _arr(value, "a")
    x0 = _arr(value, "x0")
    n = a.shape[0]
    w = _arr(value, "w") if symmetric else np.zeros(n)
    wl = np.zeros(n) if symmetric else _arr(value, "wl")
    wr = np.zeros(n) if symmetric else _arr(value, "wr")

    for i in range(n):
        if a[i] == 0.0:
            continue
        dx = x - x0[i]
        width = _width(dx, symmetric, w[i], wl[i], wr[i])
        zero = width == 0.0
        inf = np.isinf(width)
        regular = ~(zero | inf)
        t = np.tanh(_ratio(dx, width, regular))
        y += a[i] * np.where(regular, 1.0 - t * t, np.where(inf, 1.0, (dx == 0.0).astype(float)))
    return y


def evaluate_step(value: Union[float, Mapping[str, Any]], x: Any) -> np.ndarray:
    """Return the constant or smoothed steps that a ``StepProfileWidget`` value describes.

    ``f(x) = y^0 + sum_{i>=1} (y^i - y^{i-1}) / 2 * (1 + tanh((x - x0^i) / w^i))``,
    with ``w^i`` the width ``w`` or ``wl`` left and ``wr`` right of ``x0^i``.
    ``x0`` and the widths have one value per level, index 0 unused, as in the
    widget. A zero width gives a sharp step (half-way at ``x0^i``); an
    infinite width half the step everywhere.

    Args:
        value: The widget's value: a number (constant, may be ±inf) or a
            mapping with ``y``, ``x0``, ``w``, ``wl``, ``wr``, ``symmetric``
            (other keys are ignored).
        x: Coordinates (a number or an array of any shape).

    Returns:
        The profile, a float array of the shape of ``x``.

    Raises:
        TypeError: If ``value`` is neither a real number nor a mapping.
    """
    x = np.asarray(x, dtype=float)
    if not isinstance(value, Mapping):
        if isinstance(value, numbers.Real) and not isinstance(value, bool):
            return np.full(x.shape, float(value))
        raise TypeError(f"value must be a real number or a mapping, got {type(value).__name__}")

    symmetric = bool(value.get("symmetric", True))
    levels = _arr(value, "y")
    n = levels.shape[0]
    y = np.full(x.shape, levels[0])
    if n == 1:
        return y
    x0 = _arr(value, "x0")
    w = _arr(value, "w") if symmetric else np.zeros(n)
    wl = np.zeros(n) if symmetric else _arr(value, "wl")
    wr = np.zeros(n) if symmetric else _arr(value, "wr")

    for i in range(1, n):
        di = levels[i] - levels[i - 1]
        if di == 0.0:
            continue
        dx = x - x0[i]
        width = _width(dx, symmetric, w[i], wl[i], wr[i])
        zero = width == 0.0
        inf = np.isinf(width)
        regular = ~(zero | inf)
        sharp = np.where(dx > 0.0, 1.0, np.where(dx == 0.0, 0.5, 0.0))
        smooth = 0.5 * (1.0 + np.tanh(_ratio(dx, width, regular)))
        y += di * np.where(regular, smooth, np.where(inf, 0.5, sharp))
    return y
