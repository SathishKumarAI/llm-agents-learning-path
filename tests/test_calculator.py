import pytest

from agentkit.tools.calculator import calculator


@pytest.mark.parametrize(
    ("expression", "expected"),
    [("2 + 3 * 4", "14"), ("(2 + 3) * 4", "20"), ("-7 / 2", "-3.5"), ("2 ** 10", "1024")],
)
def test_calculator_does_arithmetic(expression, expected):
    assert calculator.invoke({"expression": expression}) == expected


@pytest.mark.parametrize(
    "expression", ["__import__('os').system('echo hi')", "open('x')", "a + 1", "[1, 2]"]
)
def test_calculator_refuses_anything_that_is_not_arithmetic(expression):
    with pytest.raises(ValueError, match="only numbers and"):
        calculator.invoke({"expression": expression})


def test_calculator_refuses_a_huge_power():
    with pytest.raises(ValueError, match="exponent"):
        calculator.invoke({"expression": "9 ** 999999"})
