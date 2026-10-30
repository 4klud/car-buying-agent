from strands import tool
from inventory import VEHICLES


@tool
def search_vehicles(
    max_price: float,
    vehicle_type: str = "Sedan"
) -> list:
    """
    Search vehicle sample inventory.

    Args:
        max_price: Maximum vehicle purchase price in USD.
        vehicle_type: Vehicle category, such as SUV, Sedan or Coupe.

    Returns:
        Matching vehicles from the sample inventory.
    """

    if max_price <= 0:
        return []

    matches = [
        vehicle
        for vehicle in VEHICLES
        if vehicle["price"] <= max_price
        and vehicle["type"].lower() == vehicle_type.lower()
    ]

    return matches

@tool
def calculate_payment(
    price: float,
    down_payment: float = 5000,
    annual_interest_rate: float = 7.0,
    loan_months: int = 60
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

@tool
def compare_vehicles(vehicle_ids: list[int]) -> list:
    """
    Compare sample vehicles using price and mileage.

    Args:
        vehicle_ids: List of inventory vehicle IDs.

    Returns:
        Selected vehicles ranked by lowest price,
        with mileage used as a tiebreaker.
    """

    selected = [
        vehicle
        for vehicle in VEHICLES
        if vehicle["id"] in vehicle_ids
    ]

    ranked = sorted(
        selected,
        key=lambda vehicle: (
            vehicle["price"],
            vehicle["mileage"]
        )
    )

    return [
        {
            "rank": index,
            **vehicle
        }
        for index, vehicle in enumerate(ranked, start=1)
    ]