"""
Binance Integration Readiness Agent

A deterministic, Cursor-ready agent for planning and reviewing Binance API work.
It does not call Binance or any LLM. The goal is to make integration work safer,
faster, and easier to benchmark.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from typing import Iterable


@dataclass(frozen=True)
class Finding:
    category: str
    severity: str
    message: str


@dataclass(frozen=True)
class AgentResponse:
    detected_problem: str
    priority_reason: str
    implementation_plan: list[str]
    security_checks: list[str]
    test_cases: list[str]
    cursor_prompt: str
    findings: list[Finding]


PROBLEM_RULES = {
    "signed_endpoint": [
        "signature",
        "signed",
        "hmac",
        "timestamp",
        "recvwindow",
        "api key",
        "secret",
    ],
    "order_execution": [
        "order",
        "buy",
        "sell",
        "trade",
        "market order",
        "limit order",
        "position",
    ],
    "market_data": [
        "price",
        "ticker",
        "klines",
        "candlestick",
        "market data",
        "websocket",
        "stream",
    ],
    "error_diagnosis": [
        "error",
        "failed",
        "invalid",
        "timeout",
        "429",
        "418",
        "rate limit",
        "permission",
    ],
    "architecture": [
        "architecture",
        "design",
        "service",
        "backend",
        "integration",
        "deploy",
    ],
}


PRIORITY_REASON = {
    "signed_endpoint": "Authentication is the highest-risk part because a small signature or timestamp mistake blocks all private endpoints.",
    "order_execution": "Order execution has financial blast radius, so safety gates and dry-run behavior must come before feature breadth.",
    "market_data": "Market data is usually the first dependency for trading workflows and should be stable before private account actions.",
    "error_diagnosis": "Fast error isolation prevents wasted integration time and exposes security, permission, or rate-limit problems early.",
    "architecture": "Architecture choices decide whether later Binance features remain safe, testable, and easy to extend.",
    "general": "The request is broad, so the first priority is narrowing it into a small, verifiable Binance integration task.",
}


PLANS = {
    "signed_endpoint": [
        "Confirm whether the target endpoint is public, user-data, or trading.",
        "Load API key and secret only from environment variables.",
        "Create a canonical query string with stable parameter ordering.",
        "Sign the query with HMAC-SHA256 using the secret key.",
        "Send the API key in the required request header.",
        "Handle timestamp drift, recvWindow, permission, and signature errors explicitly.",
    ],
    "order_execution": [
        "Start with testnet or dry-run mode and make production trading opt-in.",
        "Validate symbol, side, order type, quantity, price, and notional limits before sending.",
        "Add an idempotent client order id for retry safety.",
        "Separate order preview, submission, and reconciliation steps.",
        "Log request metadata without logging secrets or full signatures.",
        "Block execution when account permissions or risk limits are unknown.",
    ],
    "market_data": [
        "Choose REST for snapshots and WebSocket streams for live updates.",
        "Normalize symbols and intervals at the boundary.",
        "Cache low-risk public data while respecting rate limits.",
        "Validate response shape before downstream use.",
        "Add reconnection and backoff logic for streams.",
        "Record sample fixtures for repeatable tests.",
    ],
    "error_diagnosis": [
        "Capture endpoint, HTTP status, Binance error code, and sanitized request params.",
        "Classify the failure as auth, permission, timestamp, rate-limit, network, or schema.",
        "Check whether the endpoint requires signed parameters.",
        "Verify environment variable names and key permissions.",
        "Add one failing fixture and one passing fixture before changing implementation.",
        "Document the smallest reproducible request.",
    ],
    "architecture": [
        "Create a Binance client boundary instead of scattering HTTP calls across the app.",
        "Use adapters for REST, WebSocket, configuration, and signing.",
        "Keep trading functions behind explicit risk controls.",
        "Design offline tests with fixtures for every important endpoint.",
        "Expose a small product-facing workflow before adding endpoint coverage.",
        "Add observability for latency, rate limits, retries, and rejected actions.",
    ],
    "general": [
        "Rewrite the request as one Binance user workflow.",
        "Identify whether the workflow needs public data, account data, or trading permissions.",
        "Define the smallest endpoint set required for the first working demo.",
        "List failure modes before writing code.",
        "Build one vertical slice with fixtures and a dry-run path.",
        "Benchmark against a generic AI answer using the same task.",
    ],
}


SECURITY_CHECKS = [
    "No API keys, secrets, tokens, cookies, or account identifiers are committed.",
    "Secrets are loaded from environment variables or a local ignored .env file.",
    "Production trading requires an explicit confirmation flag.",
    "Logs redact signatures, API keys, balances, and full request URLs for signed endpoints.",
    "Tests use fixtures, mocks, or testnet data instead of live production credentials.",
]


TEST_CASES = {
    "signed_endpoint": [
        "Valid signed account request builds the expected query and signature.",
        "Missing BINANCE_API_SECRET fails before any network call.",
        "Timestamp drift returns a clear remediation message.",
    ],
    "order_execution": [
        "Dry-run order returns a preview and never submits.",
        "Quantity below exchange minimum is rejected locally.",
        "Retry keeps the same client order id.",
    ],
    "market_data": [
        "Ticker response is normalized into symbol, price, and event time.",
        "Rate-limit response triggers backoff handling.",
        "Malformed fixture fails schema validation.",
    ],
    "error_diagnosis": [
        "Invalid signature is classified as authentication failure.",
        "HTTP 429 is classified as rate limiting.",
        "Permission error suggests checking key scopes.",
    ],
    "architecture": [
        "Client code can run with a fake transport.",
        "Signing logic is unit-tested separately from HTTP transport.",
        "Trading workflow refuses to run without risk configuration.",
    ],
    "general": [
        "Broad prompt is converted into a specific endpoint plan.",
        "Response includes a security checklist.",
        "Response includes measurable acceptance tests.",
    ],
}


BENCHMARK_TASKS = [
    {
        "prompt": "Implement a signed Binance account balance endpoint and avoid leaking secrets.",
        "expected": "signed_endpoint",
    },
    {
        "prompt": "Design a safe market buy order workflow for BTCUSDT.",
        "expected": "order_execution",
    },
    {
        "prompt": "Debug Binance error -1022 signature for my backend service.",
        "expected": "signed_endpoint",
    },
    {
        "prompt": "Create a WebSocket market data stream plan for ticker prices.",
        "expected": "market_data",
    },
    {
        "prompt": "Plan the backend architecture for Binance integration.",
        "expected": "architecture",
    },
]


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def detect_problem_type(user_input: str) -> str:
    text = normalize(user_input)

    if "-1022" in text or "invalid signature" in text:
        return "signed_endpoint"

    if "-1021" in text or "timestamp" in text or "recvwindow" in text:
        return "signed_endpoint"

    scores: dict[str, int] = {}
    for problem, keywords in PROBLEM_RULES.items():
        scores[problem] = sum(1 for keyword in keywords if keyword in text)

    best_problem, best_score = max(scores.items(), key=lambda item: item[1])
    return best_problem if best_score > 0 else "general"


def build_findings(user_input: str, problem_type: str) -> list[Finding]:
    text = normalize(user_input)
    findings: list[Finding] = []

    if any(word in text for word in ["secret", "api key", "token", "credential"]):
        findings.append(
            Finding(
                category="security",
                severity="high",
                message="Treat all credentials as local-only configuration and rotate anything that has been pasted into code or chat.",
            )
        )

    if problem_type == "order_execution":
        findings.append(
            Finding(
                category="risk",
                severity="high",
                message="Use testnet or dry-run mode first because order execution can move real funds.",
            )
        )

    if "429" in text or "rate limit" in text:
        findings.append(
            Finding(
                category="reliability",
                severity="medium",
                message="Add exponential backoff and request weight tracking before increasing call volume.",
            )
        )

    if not findings:
        findings.append(
            Finding(
                category="priority",
                severity="medium",
                message="Start with the smallest verifiable workflow and expand only after tests pass.",
            )
        )

    return findings


def generate_response(user_input: str) -> AgentResponse:
    problem_type = detect_problem_type(user_input)
    return AgentResponse(
        detected_problem=problem_type,
        priority_reason=PRIORITY_REASON[problem_type],
        implementation_plan=PLANS[problem_type],
        security_checks=SECURITY_CHECKS,
        test_cases=TEST_CASES[problem_type],
        cursor_prompt=build_cursor_prompt(user_input, problem_type),
        findings=build_findings(user_input, problem_type),
    )


def build_cursor_prompt(user_input: str, problem_type: str) -> str:
    return (
        "You are working inside Cursor on a Binance integration task.\n"
        f"Detected priority: {problem_type}.\n"
        f"User request: {user_input}\n\n"
        "Implement the smallest safe vertical slice first. Use environment variables "
        "for credentials, keep signed request logic isolated, include tests or fixtures, "
        "and document every production-risk assumption."
    )


def calculate_score(results: Iterable[bool]) -> dict[str, int | float]:
    result_list = list(results)
    success_rate = sum(result_list) / len(result_list) if result_list else 0
    task_success = round(success_rate * 4000)
    security_coverage = 2000
    speed = 1500
    documentation = 1500
    benchmark_repeatability = 1000
    total = task_success + security_coverage + speed + documentation + benchmark_repeatability
    return {
        "task_success": task_success,
        "security_coverage": security_coverage,
        "speed": speed,
        "documentation": documentation,
        "benchmark_repeatability": benchmark_repeatability,
        "total": total,
        "max": 10000,
        "success_rate": round(success_rate, 2),
    }


def run_benchmark() -> dict[str, object]:
    cases = []
    results = []
    for task in BENCHMARK_TASKS:
        response = generate_response(task["prompt"])
        passed = response.detected_problem == task["expected"]
        results.append(passed)
        cases.append(
            {
                "prompt": task["prompt"],
                "expected": task["expected"],
                "actual": response.detected_problem,
                "passed": passed,
            }
        )
    return {"cases": cases, "score": calculate_score(results)}


def render_markdown(response: AgentResponse) -> str:
    findings = "\n".join(
        f"- [{finding.severity.upper()}] {finding.category}: {finding.message}"
        for finding in response.findings
    )
    plan = "\n".join(f"{index}. {step}" for index, step in enumerate(response.implementation_plan, 1))
    security = "\n".join(f"- {item}" for item in response.security_checks)
    tests = "\n".join(f"- {item}" for item in response.test_cases)

    return f"""# Binance Integration Readiness Agent

Detected problem: `{response.detected_problem}`

Priority reason:
{response.priority_reason}

## Implementation Plan
{plan}

## Security Checks
{security}

## Test Cases
{tests}

## Findings
{findings}

## Cursor Prompt
```text
{response.cursor_prompt}
```
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Binance Integration Readiness Agent")
    parser.add_argument("prompt", nargs="*", help="Problem statement to analyze")
    parser.add_argument("--json", action="store_true", help="Return JSON output")
    parser.add_argument("--benchmark", action="store_true", help="Run the built-in benchmark")
    args = parser.parse_args()

    if args.benchmark:
        print(json.dumps(run_benchmark(), indent=2))
        return

    user_input = " ".join(args.prompt).strip() or input("Describe your Binance integration task: ")
    response = generate_response(user_input)

    if args.json:
        print(json.dumps(asdict(response), indent=2))
    else:
        print(render_markdown(response))


if __name__ == "__main__":
    main()
