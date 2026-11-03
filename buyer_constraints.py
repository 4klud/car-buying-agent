def filter_vehicles(
    vehicles: list[dict],
    max_price: float,
    vehicle_type: str = "Sedan",
    max_mileage: int | None = None,
    strict_mileage: bool = False,
) -> list[dict]:
    """
    Filter vehicles based on buyer requirements.

    Args:
        vehicles: List of inventory vehicles.
        max_price: Maximum purchase price, inclusive.
        vehicle_type: Required vehicle category.
        max_mileage: Optional mileage threshold.
        strict_mileage: If True, mileage must be strictly below
                        the threshold; otherwise, it may equal it.

    Returns:
        Vehicles satisfying all supplied constraints.
    """

    if max_price <= 0:
        return []

    if max_mileage is not None and max_mileage < 0:
        raise ValueError("Maximum mileage cannot be negative.")

    return [
        vehicle
        for vehicle in vehicles
        if vehicle["price"] <= max_price
        and vehicle["type"].casefold() == vehicle_type.casefold()
        and (
            max_mileage is None
            or (
                vehicle["mileage"] < max_mileage
                if strict_mileage
                else vehicle["mileage"] <= max_mileage
            )
        )
    ]