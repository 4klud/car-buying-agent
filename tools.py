from strands import tool
from inventory import VEHICLES
from buyer_constraints import filter_vehicles
from financing import calculate_loan_payment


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
    loan_months: int,
) -> dict:
    """Calculate an estimated monthly vehicle loan payment."""

    try:
        return calculate_loan_payment(
            price=price,
            down_payment=down_payment,
            annual_interest_rate=annual_interest_rate,
            loan_months=loan_months,
        )

    except ValueError as exc:
        return {
            "error": str(exc)
        }
