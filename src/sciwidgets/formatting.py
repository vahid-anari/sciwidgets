"""Number formatting helpers shared by the parameter widgets.

Formats are ordinary Python format strings, plus a custom scientific marker
``S`` (for example ``"{:.3S}"``) rendered by :func:`pretty_sci_text`.
"""

from __future__ import annotations

import re
from typing import Literal

__all__ = [
    "format_is_valid",
    "get_numeric_format_field",
    "pretty_sci_text",
    "value_to_text",
    "is_sci_format"
]

_SCI_PAT = r"\{:[0-9]*\.(\d+)S\}"

def pretty_sci_text(
        value: float,
        sig_digits: int = 3,
        notation: Literal["plain", "html", "latex"] = "html",
        plain_from: float | None = None,
) -> str:
    """Format a float using scientific notation when appropriate.

    Args:
        value: Numeric value to format.
        sig_digits: Number of significant digits. Must be at least 1.
        notation: Output style. Supported values are ``"plain"``, ``"html"``,
            and ``"latex"``.
        plain_from: Lower end of the range written as an ordinary number,
            ``plain_from <= |x| < 10**sig_digits``. ``None`` (the default)
            keeps the range ``[1, 10**sig_digits)`` and drops trailing zeros
            there. Given, the text always has exactly ``sig_digits``
            significant digits, trailing zeros included, so it keeps its
            length while a slider moves: with 3 digits and ``plain_from=0.001``,
            0.25 → ``0.250``, 3 → ``3.00``, 530 → ``530``, 0.0005 →
            ``5.00×10⁻⁴``, 1234.5 → ``1.23×10³``. Must be positive.

    Returns:
        Formatted numeric string.

    Note:
        - Zero is returned as ``"0"`` (``"0.00"`` for 3 digits when
          ``plain_from`` is given).
        - Without ``plain_from``, values with magnitude in
          ``[1, 10**sig_digits)`` are shown in ordinary significant-digit
          form unless Python switches to exponent notation after rounding.
        - Other values are shown in mantissa-times-ten-to-the-power form.
    """
    if sig_digits < 1:
        raise ValueError("sig_digits must be >= 1")

    if notation not in {"plain", "html", "latex"}:
        raise ValueError("notation must be 'plain', 'html', or 'latex'")

    if plain_from is not None:
        if not plain_from > 0:
            raise ValueError("plain_from must be positive")
        return _fixed_digits_text(float(value), sig_digits, notation, float(plain_from))

    if value == 0:
        return "0"

    av = abs(value)

    if 1 <= av < 10 ** sig_digits:
        s = f"{value:.{sig_digits}g}"
        if "e" not in s and "E" not in s:
            if "." in s:
                int_part, frac_part = s.split(".", 1)
                return f"{int(int_part):,d}.{frac_part}"
            return f"{int(s):,d}"

    return _mantissa_text(f"{value:.{sig_digits - 1}e}", notation)


def _mantissa_text(s: str, notation: str) -> str:
    """Write ``"2.50e-01"`` as mantissa × 10 to the power, in the given notation."""
    mant_str, exp_str = s.split("e", 1)
    exp = int(exp_str)

    if notation == "html":
        return f"{mant_str}×10<sup>{exp}</sup>"
    if notation == "latex":
        return rf"{mant_str}\times 10^{{{exp}}}"
    return f"{mant_str}×10^{exp}"


def _fixed_digits_text(value: float, sig_digits: int, notation: str, plain_from: float) -> str:
    """``pretty_sci_text`` with ``plain_from``: always ``sig_digits`` significant digits.

    The range is decided on the value rounded to ``sig_digits`` digits, so a
    value that rounds up to the next power of ten (999.6 → 1.00×10³) is written
    the way its rounded form is.
    """
    sci = f"{value:.{sig_digits - 1}e}"
    if value == 0:
        return f"{0.0:#.{sig_digits}g}".rstrip(".")
    rounded = abs(float(sci))
    if plain_from <= rounded < 10 ** sig_digits:
        s = f"{abs(value):#.{sig_digits}g}"
        if "e" not in s:
            int_part, _, frac_part = s.partition(".")
            sign = "-" if value < 0 else ""
            return f"{sign}{int(int_part):,d}" + (f".{frac_part}" if frac_part else "")
    return _mantissa_text(sci, notation)

def format_is_valid(fmt: str, sample: int | float) -> bool:
    """Return whether ``fmt`` can format ``sample`` without falling back.

    Args:
        fmt: Format string, possibly using the custom ``"S"`` marker.
        sample: Value of the type the format will be used with.

    Returns:
        ``True`` if the format is usable for ``sample``.
    """
    try:
        get_numeric_format_field(fmt).format(sample)
        if not re.search(_SCI_PAT, fmt):
            fmt.format(sample)
    except (ValueError, TypeError, IndexError, KeyError):
        return False
    return True


def get_numeric_format_field(fmt: str) -> str:
    """Return a Python-compatible numeric replacement field derived from ``fmt``.

    This helper is used to configure numeric line-edit parsing and validation so
    that entered values remain consistent with a widget's display format.

    Args:
        fmt: Original format string.

    Returns:
        Full replacement field such as ``"{:.3f}"`` or ``"{:}"``.

    Note:
        - Only the first replacement field with an explicit format specifier is
          used.
        - If no such field is found, ``"{:}"`` is returned.
        - The custom scientific marker ``"S"`` is replaced with ``"g"`` because
          ``"S"`` is not a valid Python numeric format type.
    """
    m = re.search(r"\{[^{}]*:([^{}]*)\}", fmt)
    if not m:
        return "{:}"
    spec = m.group(1).replace("S", "g")
    spec = spec.replace(",", "")
    return f"{{:{spec}}}"


def value_to_text(value: int | float, fmt: str, plain_from: float | None = None) -> str:
    """Format a numeric value for display.

    Args:
        value: Numeric value to format.
        fmt: Format string, which may use ordinary Python formatting or the
            custom ``"S"`` scientific marker.
        plain_from: For the ``"S"`` marker: lower end of the range written as an
            ordinary number, with trailing zeros kept (see
            :func:`pretty_sci_text`). Ignored by other formats.

    Returns:
        Formatted text. Falls back to ``str(value)`` if formatting fails.

    Note:
        The custom scientific pattern such as ``"{:.2S}"`` is expanded using
        ``pretty_sci_text``.
    """

    if not re.search(_SCI_PAT, fmt):
        try:
            return fmt.format(value)
        except Exception:
            return str(value)

    def repl(m: re.Match) -> str:
        """Replace a custom scientific field with formatted text."""
        prec = int(m.group(1))
        return pretty_sci_text(float(value), sig_digits=prec, plain_from=plain_from)

    try:
        return re.sub(_SCI_PAT, repl, fmt)
    except Exception:
        return str(value)

def is_sci_format(fmt: str) -> bool:
    """Return whether ``fmt`` uses the custom ``S`` scientific marker.

    Args:
        fmt: Format string to inspect.

    Returns:
        ``True`` if ``fmt`` contains a field such as ``"{:.3S}"``.
    """
    return re.search(_SCI_PAT, fmt) is not None