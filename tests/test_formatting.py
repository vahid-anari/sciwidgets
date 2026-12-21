import pytest

from sciwidgets.formatting import (
    format_is_valid, get_numeric_format_field, is_sci_format, pretty_sci_text, value_to_text,
)


@pytest.mark.parametrize("value, fmt, expected", [
    (12345.678, "{:.3S}", "1.23×10<sup>4</sup>"),
    (0.01, "{:.2S}", "1.0×10<sup>-2</sup>"),
    (123.456, "{:.3S}", "123"),
    (50000, "{:.8S}", "50,000"),
    (3.14159, "{:.2f}", "3.14"),
])
def test_value_to_text(value, fmt, expected):
    assert value_to_text(value, fmt).replace("−", "-") == expected


def test_pretty_sci_text_notations():
    assert pretty_sci_text(6.67e-11, 3, notation="latex") == r"6.67\times 10^{-11}"
    assert pretty_sci_text(12345.678, 3, notation="plain") == "1.23×10^4"


def test_format_helpers():
    assert is_sci_format("{:.3S}") and not is_sci_format("{:.3f}")
    assert get_numeric_format_field("{:.3S}") == "{:.3g}"
    assert format_is_valid("{:.2f}", 1.0)
    assert not format_is_valid("{:.2q}", 1.0)


# ----- plain range for the S format -----
@pytest.mark.parametrize("value, expected", [
    (0.0005, "5.00×10^-4"),      # below plain_from
    (0.087, "0.0870"),           # trailing zeros kept
    (0.25, "0.250"),
    (3, "3.00"),
    (12.3, "12.3"),
    (530, "530"),
    (1234.5, "1.23×10^3"),       # upper end is 10**digits: no made-up zeros
    (999.6, "1.00×10^3"),        # decided on the rounded value
    (0.00099996, "0.00100"),
    (-0.25, "-0.250"),
    (0, "0.00"),
])
def test_plain_from(value, expected):
    assert pretty_sci_text(value, 3, notation="plain", plain_from=0.001) == expected


def test_plain_from_default_is_unchanged():
    assert pretty_sci_text(0.25, 3, notation="plain") == "2.50×10^-1"
    assert pretty_sci_text(3, 3, notation="plain") == "3"
    assert pretty_sci_text(0, 3) == "0"
    assert value_to_text(0.25, "{:.3S}", plain_from=0.001) == "0.250"
    assert value_to_text(0.25, "{:.2f}", plain_from=0.001) == "0.25"     # other formats ignore it
    with pytest.raises(ValueError, match="plain_from"):
        pretty_sci_text(1.0, 3, plain_from=0)
