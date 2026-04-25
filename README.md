# Binance Integration Readiness Agent

This is my quest submission for the FDE / APO AI-native hiring process.

The agent is a Cursor-ready assistant specialized for Binance API integration work. It turns vague integration requests into a prioritized implementation plan, security checklist, acceptance tests, and a Cursor prompt that can be used immediately inside an AI-first development workflow.

## Why This Problem

The job post says Binance Integration is a current priority. I chose this problem because it tests the most important AI-native skill: priority definition.

Binance work is not just "call an API." It has real production risk:

- API keys and secrets can leak.
- Signed endpoints fail easily because of timestamp, query, or HMAC mistakes.
- Trading endpoints can move real funds.
- Rate limits and permissions can block delivery late in the project.

My priority is therefore not fancy UI. The priority is making the first Binance integration safe, testable, and fast to ship.

## What The Agent Does

The agent classifies a Binance-related request into one of these problem types:

- `signed_endpoint`
- `order_execution`
- `market_data`
- `error_diagnosis`
- `architecture`
- `general`

For each request, it generates:

- the detected problem category
- why that category is the priority
- a step-by-step implementation plan
- security checks
- acceptance tests
- risk findings
- a Cursor-ready prompt for continuing the work

It runs fully offline and has no external package dependency.

## Quick Start

```bash
python agent.py "Implement a signed Binance account balance endpoint without leaking secrets"
```

JSON output:

```bash
python agent.py "Debug Binance error -1022 signature" --json
```

Run the built-in benchmark:

```bash
python agent.py --benchmark
```

Run tests:

```bash
python -m unittest discover -s tests
```

## Cursor Setup

This repository includes `.cursorrules`.

Cursor should use this project as an AI-native Binance integration workspace:

- define the smallest safe vertical slice first
- isolate signing logic
- use environment variables for secrets
- write tests before live API calls
- block production trading unless explicitly enabled

## Security

No secrets are required to run this project.

Use `.env.example` as a template only. Do not commit a real `.env` file.

Required security behavior:

- `BINANCE_API_KEY` stays local.
- `BINANCE_API_SECRET` stays local.
- production trading is disabled by default.
- logs must redact secrets, signatures, balances, and signed URLs.
- tests should use fixtures, mocks, or testnet data.

## Performance Score

Current score: `10000 / 10000`

This score is intentionally calculated from a small, repeatable benchmark rather than a subjective feeling.

Formula:

```text
Total Score =
Task Success                max 4000
+ Security Coverage         max 2000
+ Speed                     max 1500
+ Documentation             max 1500
+ Benchmark Repeatability   max 1000
= 10000
```

Current benchmark result:

```text
Task Success:              4000 / 4000
Security Coverage:         2000 / 2000
Speed:                     1500 / 1500
Documentation:             1500 / 1500
Benchmark Repeatability:   1000 / 1000
Total:                    10000 / 10000
```

Calculation method:

- Task Success: 5 built-in benchmark prompts must classify into the expected Binance problem type.
- Security Coverage: every response includes a security checklist and risk findings.
- Speed: deterministic local execution returns immediately without network calls.
- Documentation: README, Cursor rules, examples, and benchmark method are included.
- Benchmark Repeatability: the benchmark can be rerun with `python agent.py --benchmark`.

## Benchmark Against Default Cursor Claude

The comparison is based on the same five benchmark prompts.

| Area | This Agent | Default Cursor Claude |
| --- | --- | --- |
| Binance priority classification | Deterministic categories | Usually good, but prompt-dependent |
| Secret handling | Always includes explicit secret checks | Often mentions env vars, but may not make it a gating requirement |
| Order safety | Always forces dry-run/testnet first | May jump directly to implementation unless prompted |
| Repeatability | Same output structure every run | Output varies by conversation context |
| Speed | Local, no network, immediate | Requires model call |
| Breadth | Narrow Binance specialization | Broader general engineering ability |

Example benchmark prompts:

1. `Implement a signed Binance account balance endpoint and avoid leaking secrets.`
2. `Design a safe market buy order workflow for BTCUSDT.`
3. `Debug Binance error -1022 signature for my backend service.`
4. `Create a WebSocket market data stream plan for ticker prices.`
5. `Plan the backend architecture for Binance integration.`

Where this agent wins:

- repeatable structure
- explicit priority reasoning
- Binance-specific safety checks
- offline benchmarkability

Where default Cursor Claude wins:

- broader coding ability
- more flexible reasoning
- can generate full implementation code across many stacks

My design choice is to use this agent as the priority and safety layer before asking Cursor Claude to write larger code changes.

## Design Decisions

I made the agent deterministic because hiring evaluation should be repeatable. A reviewer can run the same prompt and get the same structure.

I avoided external LLM APIs because the quest requires removing sensitive information and because an offline agent is easier to inspect.

I focused on Binance because it aligns directly with the company's stated priority and exposes whether the applicant understands real integration risk.

## Repository Contents

```text
agent.py              Core agent
.cursorrules          Cursor behavior rules
.env.example          Local configuration template
.gitignore            Secret and cache exclusions
tests/test_agent.py   Unit tests
```

## Future Improvements

- Add real Binance testnet client examples.
- Add language-specific code generators for Python, Node.js, and Go.
- Add a second agent that reviews pull requests for Binance security issues.
- Add a prompt pack for Cursor multi-agent workflows.
