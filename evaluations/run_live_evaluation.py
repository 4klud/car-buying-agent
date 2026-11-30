
import argparse
import json
import time

from datetime import datetime, timezone
from pathlib import Path


from agent import create_agent
from evaluations.evaluation_hooks import EvaluationTraceHook
from evaluations.scoring import (
    score_case,
    summarize_scores,
)



BASE_DIR = Path(__file__).resolve().parent
DATASET = BASE_DIR / "evaluation_cases.json"
REPORT_DIR = BASE_DIR / "reports"


def load_evaluation_cases():
    """Load evaluation scenarios from the JSON dataset."""

    with DATASET.open(encoding="utf-8") as file:
        data = json.load(file)

    return data["cases"]


def evaluate_case(case):
    """Execute one evaluation case using a fresh agent."""

    print(f"\n{'=' * 60}")
    print(f"Evaluation ID: {case['id']}")
    print(f"Category: {case['category']}")
    print(f"Query: {case['query']}")
    print("=" * 60)

    start_time = time.perf_counter()
    trace_hook = EvaluationTraceHook()

    result = {
        "id": case["id"],
        "category": case["category"],
        "query": case["query"],
        "expected": case["expected"],
        "execution_status": "error",
        "response": None,
        "latency_seconds": None,
        "error": None,
        "tool_calls": [],
    }

    try:
        agent = create_agent(
            stateless=True,
            additional_hooks=[trace_hook],
        )

        response = agent(case["query"])

        result["response"] = str(response)
        result["execution_status"] = "success"

    except Exception as error:
        result["error"] = str(error)

    finally:
        result["latency_seconds"] = round(
            time.perf_counter() - start_time,
            3,
        )

    result["tool_calls"] = trace_hook.get_tool_calls()
    result["evaluation_score"] = score_case(result)

    print(f"\nStatus: {result['execution_status']}")
    print(f"Latency: {result['latency_seconds']} seconds")

    if result["response"]:
        print(f"\nResponse:\n{result['response']}")

    if result["error"]:
        print(f"\nError: {result['error']}")

    print(f"\nTool calls captured: {len(result['tool_calls'])}")

    for tool_call in result["tool_calls"]:
        print(f"\nTool: {tool_call['tool_name']}")
        print(f"Status: {tool_call['status']}")

        print(
            "Arguments:",
            json.dumps(
                tool_call["arguments"],
                indent=2,
            ),
        )

        print(
            f"Duration: "
            f"{tool_call['duration_seconds']} seconds"
        )

    score = result["evaluation_score"]

    print("\nDETERMINISTIC QUALITY SCORE")
    print("-" * 40)

    print(
        f"Result: "
        f"{'PASS' if score['passed'] else 'FAIL'}"
    )

    print(
        f"Checks passed: "
        f"{score['passed_checks']}/"
        f"{score['total_checks']}"
    )

    print(
        f"Score: {score['score_percent']}%"
    )

    for name, passed in score["checks"].items():
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}")

    print(
        "Response quality: "
        f"{score['response_quality']}"
    )

    return result


def save_report(results):
    """Save evaluation results as a timestamped JSON report."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y%m%dT%H%M%S%fZ")

    report_path = (
        REPORT_DIR / f"live_evaluation_{timestamp}.json"
    )

    successful = sum(
        result["execution_status"] == "success"
        for result in results
    )

    total = len(results)

    quality_summary = summarize_scores([
        result["evaluation_score"]
        for result in results
    ])

    report = {
        "timestamp": now.isoformat(),
        "evaluation_type": "live_llm",
        "model": "us.anthropic.claude-sonnet-4-6",
        "region": "us-west-2",
        "agent_mode": "stateless",
        "summary": {
            "total_cases": total,
            "successful_executions": successful,
            "failed_executions": total - successful,
            "execution_success_rate": round(
                successful / total * 100, 2
            ) if total else 0,
        },

        "quality_summary": quality_summary,
        "results": results,
    }

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return (
        report_path,
        report["summary"],
        quality_summary,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Run live Car-Buying Agent evaluations."
    )

    parser.add_argument(
        "--case",
        help="Run a specific evaluation case, e.g. EVAL-001.",
    )

    args = parser.parse_args()

    cases = load_evaluation_cases()

    if args.case:
        cases = [
            case for case in cases
            if case["id"] == args.case
        ]

    if not cases:
        parser.error("No matching evaluation cases found.")

    print("\nCar-Buying Agent — Live LLM Evaluation")
    print(f"Evaluation cases: {len(cases)}")
    print("Model: Claude Sonnet 4.6")
    print("Agent mode: stateless")

    results = [
        evaluate_case(case)
        for case in cases
    ]

    report_path, summary, quality_summary = (
        save_report(results)
    )

    print(f"\n{'=' * 60}")
    print("EVALUATION EXECUTION SUMMARY")
    print("=" * 60)

    print(f"Total cases: {summary['total_cases']}")
    print(
        f"Successful executions: "
        f"{summary['successful_executions']}"
    )
    print(
        f"Failed executions: "
        f"{summary['failed_executions']}"
    )
    print(
        f"Execution success rate: "
        f"{summary['execution_success_rate']}%"
    )

    print(f"\n{'=' * 60}")
    print("DETERMINISTIC QUALITY SUMMARY")
    print("=" * 60)

    print(
        f"Total cases: "
        f"{quality_summary['total_cases']}"
    )

    print(
        f"Passed cases: "
        f"{quality_summary['passed_cases']}"
    )

    print(
        f"Failed cases: "
        f"{quality_summary['failed_cases']}"
    )

    print(
        f"Quality pass rate: "
        f"{quality_summary['pass_rate']}%"
    )

    print(f"\nReport saved to: {report_path}")

    return 1 if (
        summary["failed_executions"]
        or quality_summary["failed_cases"]
    ) else 0


if __name__ == "__main__":
    raise SystemExit(main())

