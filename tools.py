from strands import tool
from inventory import VEHICLES
from buyer_constraints import filter_vehicles


@tool
def search_vehicles(
    max_price: float,
    vehicle_type: str = "Sedan",
    max_mileage: int | None = None,
    strict_mileage: bool = False,
) -> list:
    """
    Search vehicle sample inventory using buyer constraints.

    Args:
        max_price: Maximum vehicle purchase price in USD.
        vehicle_type: Vehicle category, such as SUV, Sedan or Coupe.
        max_mileage: Optional mileage threshold.
        strict_mileage: If True, mileage must be strictly below
                        the threshold; otherwise, it may equal it.

    """

    return filter_vehicles(
        vehicles=VEHICLES,
        max_price=max_price,
        vehicle_type=vehicle_type,
        max_mileage=max_mileage,
        strict_mileage=strict_mileage
    )

@tool
def compare_vehicles(vehicle_ids: list[int]) -> list:
    """Compare sample vehicles by price, mileage, and year."""

    selected = [
        vehicle
        for vehicle in VEHICLES
        if vehicle["id"] in vehicle_ids
    ]

    return sorted(
        selected,
        key=lambda vehicle: (
            vehicle["price"],
            vehicle["mileage"]
        )
    )

@tool
def calculate_payment(
    price: float,
    down_payment: float,
    annual_interest_rate: float,
    loan_months: int
) -> dict:
    """
    Calculate an estimated fixed-rate monthly auto loan payment.

    Args:
        price: Vehicle purchase price in USD.
        down_payment: Amount paid upfront in USD.
        annual_interest_rate: Annual percentage interest rate.
        loan_months: Number of monthly payments.

    Returns:
        Loan amount, estimated monthly payment, and interest cost.
    """

    if price <= 0:
        return {"error": "Vehicle price must be positive."}

    if down_payment < 0 or down_payment > price:
        return {"error": "Invalid down payment."}

    if annual_interest_rate < 0:
        return {"error": "Interest rate cannot be negative."}

    if loan_months <= 0:
        return {"error": "Loan term must be positive."}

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

    total_paid = monthly_payment * loan_months
    total_interest = total_paid - principal

    return {
        "vehicle_price": price,
        "down_payment": down_payment,
        "loan_amount": principal,
        "annual_interest_rate": annual_interest_rate,
        "loan_months": loan_months,
        "monthly_payment": round(monthly_payment, 2),
        "total_interest": round(total_interest, 2),
        "note": (
            "Estimate excludes taxes, registration, dealer fees, "
            "insurance, maintenance, and other ownership costs."
        )
    }