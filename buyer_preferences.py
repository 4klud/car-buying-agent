import json
import os
import tempfile
from pathlib import Path

from session import SESSION_DIRECTORY


PROFILE_DIRECTORY = SESSION_DIRECTORY / "profiles"

ALLOWED_FIELDS = {
    "vehicle_type",
    "max_price",
    "max_mileage",
    "down_payment",
    "apr",
    "loan_months",
}


def validate_session_id(session_id: str):
    if (
        not isinstance(session_id, str)
        or not session_id
        or not all(
            c.isalnum() or c in "-_"
            for c in session_id
        )
    ):
        raise ValueError("Invalid session ID")


def validate_preferences(preferences: dict):
    unknown = set(preferences) - ALLOWED_FIELDS

    if unknown:
        raise ValueError(f"Unknown preference fields: {unknown}")

    for field in ("max_price", "max_mileage", "down_payment", "apr"):
        value = preferences.get(field)

        if value is not None:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{field} must be numeric")

            if value < 0:
                raise ValueError(f"{field} cannot be negative")

    if preferences.get("max_price") is not None:
        if preferences["max_price"] <= 0:
            raise ValueError("max_price must be positive")

    if preferences.get("max_mileage") is not None:
        if not isinstance(preferences["max_mileage"], int):
            raise ValueError("max_mileage must be an integer")

    if preferences.get("vehicle_type") is not None:
        if (
            not isinstance(preferences["vehicle_type"], str)
            or not preferences["vehicle_type"].strip()
        ):
            raise ValueError("vehicle_type must be nonempty text")

    months = preferences.get("loan_months")

    if months is not None:
        if isinstance(months, bool) or not isinstance(months, int) or months <= 0:
            raise ValueError("loan_months must be a positive integer")


class BuyerPreferenceStore:
    def __init__(self, directory=PROFILE_DIRECTORY):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, session_id):
        validate_session_id(session_id)
        return self.directory / f"{session_id}.json"

    def load(self, session_id):
        path = self._path(session_id)

        if not path.exists():
            return {}

        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def update(self, session_id, **changes):
        validate_preferences(changes)

        current = self.load(session_id)
        updated = {**current, **changes}

        validate_preferences(updated)

        path = self._path(session_id)

        # Write atomically to avoid partially written JSON files.
        fd, temporary_path = tempfile.mkstemp(
            dir=self.directory,
            prefix=".profile-",
            suffix=".tmp",
        )

        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(updated, file, indent=2)

            os.replace(temporary_path, path)

        finally:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)

        return updated