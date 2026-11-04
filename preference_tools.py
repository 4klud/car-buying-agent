
from strands import tool

from buyer_preferences import (
    BuyerPreferenceStore,
    validate_session_id,
)
from financing import calculate_loan_payment


def create_preference_tools(session_id: str):
    """
    Create preference tools bound to one buyer session.

    The LLM cannot override the session ID.
    """

    validate_session_id(session_id)
    store = BuyerPreferenceStore()

    @tool
    def save_buyer_preferences(
        vehicle_type: str | None = None,
        max_price: float | None = None,
        max_mileage: int | None = None,
        down_payment: float | None = None,
        apr: float | None = None,
        loan_months: int | None = None,
    ) -> dict:
        """Save explicitly provided buyer preferences.

        Only provide fields that the buyer has stated or confirmed.
        Never invent missing preferences.
        APR is expressed as a percentage, such as 7.0 for 7%.
        """

        changes = {
            key: value
            for key, value in {
                "vehicle_type": vehicle_type,
                "max_price": max_price,
                "max_mileage": max_mileage,
                "down_payment": down_payment,
                "apr": apr,
                "loan_months": loan_months,
            }.items()
            if value is not None
        }

        if not changes:
            return {
                "status": "error",
                "message": "No preferences were provided.",
            }

        try:
            preferences = store.update(session_id, **changes)
        except ValueError as exc:
            return {
                "status": "error",
                "message": str(exc),
            }

        return {
            "status": "success",
            "preferences": preferences,
        }

    @tool
    def get_buyer_preferences() -> dict:
        """Retrieve saved preferences for the active buyer session."""

        return {
            "status": "success",
            "preferences": store.load(session_id),
        }

    @tool
    def calculate_saved_financing(vehicle_price: float) -> dict:
        """Calculate a vehicle payment using the active buyer's saved
        down payment, APR, and loan term.

        Use this when the buyer requests financing with saved preferences.
        """

        preferences = store.load(session_id)

        required = ("down_payment", "apr", "loan_months")

        missing = [
            field
            for field in required
            if preferences.get(field) is None
        ]

        if missing:
            return {
                "status": "error",
                "message": "Missing saved financing preferences",
                "missing_fields": missing,
            }

        try:
            result = calculate_loan_payment(
                price=vehicle_price,
                down_payment=preferences["down_payment"],
                annual_interest_rate=preferences["apr"],
                loan_months=preferences["loan_months"],
            )

        except ValueError as exc:
            return {
                "status": "error",
                "message": str(exc),
            }

        return {
            "status": "success",
            "financing": result,
            "saved_preferences": {
                "down_payment": preferences["down_payment"],
                "apr": preferences["apr"],
                "loan_months": preferences["loan_months"],
            },
        }

    return [
        save_buyer_preferences,
        get_buyer_preferences,
        calculate_saved_financing,
    ]
