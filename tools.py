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
    make: str | None = None,
    model: str | None = None,
    min_year: int | None = None,
    max_year: int | None = None,
    fuel: str | None = None,
    sort_by: str = "price",
    descending: bool = False,
    limit: int | None = None,
) -> list:
    """
    Search synthetic vehicle inventory using buyer constraints.

    Args:
        max_price: Maximum purchase price in USD.
        vehicle_type: Vehicle category, such as SUV or Sedan.
        max_mileage: Optional maximum mileage.
        strict_mileage: Exclude vehicles equal to the mileage limit.
        make: Optional manufacturer.
        model: Optional model name.
        min_year: Optional minimum model year.
        max_year: Optional maximum model year.
        fuel: Optional fuel type.
        sort_by: Sort by price, mileage, or year.
        descending: Sort highest first when True.
        limit: Optional maximum number of results.
    """
    return filter_vehicles(
        vehicles=VEHICLES,
        max_price=max_price,
        vehicle_type=vehicle_type,
        max_mileage=max_mileage,
        strict_mileage=strict_mileage,
        make=make,
        model=model,
        min_year=min_year,
        max_year=max_year,
        fuel=fuel,
        sort_by=sort_by,
        descending=descending,
        limit=limit,
    )


@tool
def compare_vehicles(vehicle_ids: list[str]) -> list:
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
