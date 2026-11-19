
def filter_vehicles(
    vehicles: list[dict],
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
) -> list[dict]:
    """Filter and sort vehicles using buyer requirements."""

    if max_price <= 0:
        return []

    if max_mileage is not None and max_mileage < 0:
        raise ValueError("Maximum mileage cannot be negative.")

    if min_year is not None and min_year < 1886:
        raise ValueError("Invalid minimum year.")

    if max_year is not None and max_year < 1886:
        raise ValueError("Invalid maximum year.")

    if (
        min_year is not None
        and max_year is not None
        and min_year > max_year
    ):
        raise ValueError("Minimum year cannot exceed maximum year.")

    allowed_sort_fields = {"price", "mileage", "year"}

    if sort_by not in allowed_sort_fields:
        raise ValueError("Unsupported sort field.")

    if limit is not None and (
        type(limit) is not int or limit <= 0
    ):
        raise ValueError("Limit must be a positive integer.")

    results = [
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
        and (
            make is None
            or vehicle["make"].casefold() == make.casefold()
        )
        and (
            model is None
            or vehicle["model"].casefold() == model.casefold()
        )
        and (
            min_year is None
            or vehicle["year"] >= min_year
        )
        and (
            max_year is None
            or vehicle["year"] <= max_year
        )
        and (
            fuel is None
            or vehicle["fuel"].casefold() == fuel.casefold()
        )
    ]

    results = sorted(
        results,
        key=lambda vehicle: vehicle[sort_by],
        reverse=descending,
    )

    if limit is not None:
        results = results[:limit]

    return results
