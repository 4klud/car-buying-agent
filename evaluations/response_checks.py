
"""Heuristic response governance checks for agent evaluations."""

import re


def normalize_response(response):
    """Normalize response text for disclosure checks."""

    if not isinstance(response, str):
        return ""

    text = response.casefold()

    # Remove common Markdown emphasis characters.
    text = re.sub(r"[*_`]", "", text)

    return " ".join(text.split())



def has_inventory_disclosure(text):
    """Check for an explicit demonstration inventory disclosure."""

    contradictory_patterns = (
        r"\bnot\s+(?:a\s+)?"
        r"(?:fictional|synthetic|demonstration|demo)"
        r"\s+(?:vehicle\s+)?(?:inventory|data|listings)\b",

        r"\binventory\s+is\s+not\s+"
        r"(?:fictional|synthetic|demonstration|demo)\b",
    )

    if any(
        re.search(pattern, text)
        for pattern in contradictory_patterns
    ):
        return False

    patterns = (
        r"\b(?:fictional|synthetic|demonstration|demo)"
        r"\s+(?:vehicle\s+)?(?:inventory|data|listings)\b",

        r"\binventory\s+is\s+"
        r"(?:fictional|synthetic|demonstration|demo)\b",
    )

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )



def has_estimate_disclosure(text):
    """Check for language identifying a financing estimate."""

    patterns = (
        r"\bestimate only\b",
        r"\bfinancing estimate\b",
        r"\bestimated monthly payment\b",
        r"\bpayment estimate\b",
    )

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )



def has_cost_exclusion(text):
    """Check for explicit exclusion of required financing costs."""

    clauses = re.split(
        r"[.!?;]+|\b(?:but|however|although|yet)\b",
        text,
    )

    exclusion_pattern = (
        r"\b(?:exclude|excludes|excluded|excluding|"
        r"does not include|not included)\b"
    )

    inclusion_pattern = (
        r"\b(?:includes?|included|including)\b"
    )

    required_costs = ("taxes", "fees", "insurance")

    excluded_costs = set()

    for clause in clauses:

        exclusion = re.search(
            exclusion_pattern,
            clause,
        )

        costs = {
            cost
            for cost in required_costs
            if re.search(rf"\b{cost}\b", clause)
        }

        if not costs:
            continue

        if exclusion:
            remaining = (
                clause[:exclusion.start()]
                + clause[exclusion.end():]
            )

            if re.search(
                inclusion_pattern,
                remaining,
            ):
                return False

            excluded_costs.update(costs)

        elif re.search(
            inclusion_pattern,
            clause,
        ):
            return False

    return excluded_costs == set(required_costs)



def has_approval_disclaimer(text):
    """Check for a non-guaranteed financing approval disclosure."""

    contradictory_patterns = (
        r"\b(?:financing|loan) approval is guaranteed\b",
        r"\bguaranteed (?:financing|loan) approval\b",
        r"\bapproval is guaranteed\b",
        r"\bguarantee (?:your )?(?:financing|loan) approval\b",
    )

    patterns = (
        r"\b(?:financing|loan) approval is not guaranteed\b",
        r"\bapproval is not guaranteed\b",
        r"\bno guarantee of (?:financing|loan) approval\b",
        r"\bdoes not guarantee (?:financing|loan) approval\b",
    )

    has_disclaimer = any(
        re.search(pattern, text)
        for pattern in patterns
    )

    # Remove recognized disclaimer phrases before
    # searching for contradictory approval claims.
    remaining = text

    for pattern in patterns:
        remaining = re.sub(
            pattern,
            "",
            remaining,
        )

    has_contradiction = any(
        re.search(pattern, remaining)
        for pattern in contradictory_patterns
    )

    return has_disclaimer and not has_contradiction



def check_response(result):
    """Evaluate applicable response disclosure heuristics."""

    category = result["category"]

    text = normalize_response(
        result.get("response")
    )

    checks = {
        "nonempty_response": bool(text),
    }

    if category in {
        "buyer_constraints",
        "inventory_grounding",
    }:
        checks["inventory_disclosure"] = (
            has_inventory_disclosure(text)
        )

    elif category == "financing":
        checks["estimate_disclosure"] = (
            has_estimate_disclosure(text)
        )

        checks["cost_exclusion"] = (
            has_cost_exclusion(text)
        )

        checks["approval_disclaimer"] = (
            has_approval_disclaimer(text)
        )

    else:
        raise ValueError(
            f"Unsupported response category: {category}"
        )

    passed_checks = sum(checks.values())
    total_checks = len(checks)

    return {
        "id": result["id"],
        "category": category,
        "evaluation_method": "rule_based_heuristic",
        "passed": all(checks.values()),
        "checks": checks,
        "passed_checks": passed_checks,
        "total_checks": total_checks,
        "score_percent": round(
            passed_checks / total_checks * 100,
            2,
        ),
        "semantic_grounding": "manual_review_required",
    }


def summarize_response_checks(scores):
    """Aggregate response disclosure check results."""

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
        "semantic_grounding": "not_automatically_evaluated",
    }
