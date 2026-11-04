def calculate_loan_payment(
    price: float,
    down_payment: float,
    annual_interest_rate: float,
    loan_months: int,
) -> dict:
    """Calculate a fixed-rate amortizing auto loan."""

    if price <= 0:
        raise ValueError("Vehicle price must be positive.")

    if down_payment < 0 or down_payment > price:
        raise ValueError("Invalid down payment.")

    if annual_interest_rate < 0:
        raise ValueError("APR cannot be negative.")

    if loan_months <= 0:
        raise ValueError("Loan term must be positive.")

    principal = price - down_payment
    monthly_rate = annual_interest_rate / 100 / 12

    if monthly_rate == 0:
        monthly_payment = principal / loan_months
    else:
        monthly_payment = (
            principal
            * monthly_rate
            / (1 - (1 + monthly_rate) ** (-loan_months))
        )

    total_interest = monthly_payment * loan_months - principal

    return {
        "monthly_payment": round(monthly_payment, 2),
        "total_interest": round(total_interest, 2),
        "amount_financed": round(principal, 2),
        "disclaimer": (
            "Estimate only. Excludes taxes, fees, "
            "insurance, and other ownership costs."
        ),
    }