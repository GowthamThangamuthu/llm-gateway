from decimal import Decimal

from app.services.cost_calculator import calculate_estimated_cost


def test_calculate_cost_with_tokens():
    result = calculate_estimated_cost(
        input_tokens=120,
        output_tokens=250,
    )

    assert result == Decimal("0.000661")


def test_calculate_cost_with_zero_tokens():
    result = calculate_estimated_cost(
        input_tokens=0,
        output_tokens=0,
    )

    assert result == Decimal("0.000000")


def test_calculate_cost_with_only_input_tokens():
    result = calculate_estimated_cost(
        input_tokens=1000,
        output_tokens=0,
    )

    assert result == Decimal("0.000300")


def test_calculate_cost_with_only_output_tokens():
    result = calculate_estimated_cost(
        input_tokens=0,
        output_tokens=1000,
    )

    assert result == Decimal("0.002500")
