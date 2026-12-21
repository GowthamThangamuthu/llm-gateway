from decimal import Decimal, ROUND_HALF_UP

from app.config import settings


MILLION = Decimal("1000000")
COST_PRECISION = Decimal("0.000001")


def calculate_estimated_cost(
    input_tokens: int,
    output_tokens: int,
) -> Decimal:
    """Calculate estimated cost using configured paid-tier prices."""

    input_price = Decimal(str(settings.gemini_input_price_per_million))
    output_price = Decimal(str(settings.gemini_output_price_per_million))

    input_cost = Decimal(input_tokens) * input_price / MILLION

    output_cost = Decimal(output_tokens) * output_price / MILLION

    total_cost = input_cost + output_cost

    return total_cost.quantize(
        COST_PRECISION,
        rounding=ROUND_HALF_UP,
    )
