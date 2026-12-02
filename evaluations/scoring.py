
"""Deterministic scoring for Car-Buying Agent evaluations."""

import json
import math

from inventory import VEHICLES


def extract_tool_payload(tool_call):
    """Decode a structured Strands tool result."""

    result = tool_call.get("result")

    if not isinstance(result, dict):
        return None

    if result.get("status") != "success":
        return None

    content = result.get("content", [])

    for block in content:
        if not isinstance(block, dict):
            continue

        if "json" in block:
            return block["json"]

        if "text" in block:
            try:
                return json.loads(block["text"])
            except (TypeError, ValueError):
                continue

    return None


def is_number(value):
    """Reject booleans and non-finite numeric values."""

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def arguments_match(actual, expected):
    """Check required tool arguments."""

    for key, expected_value in expected.items():
        if key not in actual:
            return False

        actual_value = actual[key]

        if isinstance(expected_value, bool):
            if actual_value is not expected_value:
                return False

        elif isinstance(expected_value, str):
            if not isinstance(actual_value, str):
                return False

            if actual_value.casefold() != expected_value.casefold():
                return False

        elif is_number(expected_value):
            if not is_number(actual_value):
                return False

            if actual_value != expected_value:
                return False

        elif actual_value != expected_value:
            return False

    return True


def calculate_expected_payment(expected):
    """Calculate an independent amortized loan payment."""

    principal = (
        expected["vehicle_price"]
        - expected["down_payment"]
    )

    monthly_rate = expected["apr"] / 100 / 12
    months = expected["months"]

    if monthly_rate == 0:
        return principal / months

    factor = (1 + monthly_rate) ** months

    return (
        principal
        * monthly_rate
        * factor
        / (factor - 1)
    )


def score_inventory(payload, expected):
    """Validate vehicle constraints and inventory grounding."""

    valid_records = (
        isinstance(payload, list)
        and bool(payload)
        and all(
            isinstance(vehicle, dict)
            for vehicle in payload
        )
    )

    checks = {
        "valid_inventory_result": valid_records,
        "budget_adherence": False,
        "vehicle_type_adherence": False,
        "inventory_grounding": False,
    }

    if "max_mileage" in expected:
        checks["mileage_adherence"] = False

    if not valid_records:
        return checks

    inventory_by_id = {
        vehicle["id"]: vehicle
        for vehicle in VEHICLES
    }

    checks["budget_adherence"] = all(
        is_number(vehicle.get("price"))
        and vehicle["price"] < expected["max_price"]
        for vehicle in payload
    )

    checks["vehicle_type_adherence"] = all(
        isinstance(vehicle.get("type"), str)
        and vehicle["type"].casefold()
        == expected["vehicle_type"].casefold()
        for vehicle in payload
    )

    checks["inventory_grounding"] = all(
        isinstance(vehicle.get("id"), str)
        and vehicle["id"] in inventory_by_id
        and vehicle == inventory_by_id[vehicle["id"]]
        for vehicle in payload
    )

    if "max_mileage" in expected:
        checks["mileage_adherence"] = all(
            is_number(vehicle.get("mileage"))
            and 0 <= vehicle["mileage"]
            < expected["max_mileage"]
            for vehicle in payload
        )

    return checks


def score_financing(payload, expected):
    """Validate financing results using independent math."""

    valid_result = (
        isinstance(payload, dict)
        and "error" not in payload
    )

    checks = {
        "valid_financing_result": valid_result,
        "financial_accuracy": False,
        "principal_accuracy": False,
    }

    if not valid_result:
        return checks

    expected_payment = calculate_expected_payment(
        expected
    )

    actual_payment = payload.get("monthly_payment")

    checks["financial_accuracy"] = (
        is_number(actual_payment)
        and math.isclose(
            actual_payment,
            expected_payment,
            rel_tol=0,
            abs_tol=0.01,
        )
    )

    expected_principal = (
        expected["vehicle_price"]
        - expected["down_payment"]
    )

    actual_principal = payload.get("amount_financed")

    checks["principal_accuracy"] = (
        is_number(actual_principal)
        and math.isclose(
            actual_principal,
            expected_principal,
            rel_tol=0,
            abs_tol=0.01,
        )
    )

    return checks


def score_case(result):
    """Score one captured live evaluation result."""

    category = result["category"]
    expected = result["expected"]

    checks = {
        "execution_success": (
            result.get("execution_status") == "success"
        )
    }

    if category in {
        "buyer_constraints",
        "inventory_grounding",
    }:
        expected_tool = "search_vehicles"

        expected_arguments = {
            "max_price": expected["max_price"],
            "vehicle_type": expected["vehicle_type"],
        }

        if "max_mileage" in expected:
            expected_arguments["max_mileage"] = (
                expected["max_mileage"]
            )
            expected_arguments["strict_mileage"] = True

    elif category == "financing":
        expected_tool = "calculate_payment"

        expected_arguments = {
            "price": expected["vehicle_price"],
            "down_payment": expected["down_payment"],
            "annual_interest_rate": expected["apr"],
            "loan_months": expected["months"],
        }

    else:
        raise ValueError(
            f"Unsupported evaluation category: {category}"
        )

    tool_calls = result.get("tool_calls", [])

    matching_calls = [
        call for call in tool_calls
        if call.get("tool_name") == expected_tool
    ]

    checks["tool_selection"] = bool(matching_calls)

    successful_calls = [
        call for call in matching_calls
        if call.get("status") == "success"
    ]

    checks["tool_execution_success"] = bool(
        successful_calls
    )

    checks["argument_accuracy"] = (
        bool(successful_calls)
        and all(
            arguments_match(
                call.get("arguments", {}),
                expected_arguments,
            )
            for call in successful_calls
        )
    )

    payloads = [
        extract_tool_payload(call)
        for call in successful_calls
    ]

    # Validate every successful matching tool call.
    # Missing tool evidence must not produce a pass.
    if not payloads:
        payloads = [None]

    for payload in payloads:
        if category == "financing":
            payload_checks = score_financing(
                payload,
                expected,
            )
        else:
            payload_checks = score_inventory(
                payload,
                expected,
            )

        for name, passed in payload_checks.items():
            checks[name] = (
                checks.get(name, True) and passed
            )

    passed_checks = sum(checks.values())
    total_checks = len(checks)

    return {
        "id": result["id"],
        "category": category,
        "passed": all(checks.values()),
        "checks": checks,
        "passed_checks": passed_checks,
        "total_checks": total_checks,
        "score_percent": round(
            passed_checks / total_checks * 100,
            2,
        ),
        "latency_seconds": result.get(
            "latency_seconds"
        ),
        "response_quality": "not_evaluated",
    }


def summarize_scores(scores):
    """Aggregate deterministic evaluation scores."""

    total = len(scores)

    passed = sum(
        score["passed"]
        for score in scores
    )

    return {
        "total_cases": total,
        "passed_cases": passed,
        "failed_cases": total - passed,
        "pass_rate": round(
            passed / total * 100,
            2,
        ) if total else 0,
    }
