"""Small analytical fixtures for research-software reproducibility."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import time


def lagged_pnl(observed_returns, exposures, cost=0.0):
    """Exposure decided after one observation is applied only to the next.

    Each period starts with the prior decision. Initial position is zero.
    Missing observations are rejected; no imputed execution or price.
    """
    if len(observed_returns) != len(exposures) or not observed_returns:
        raise ValueError("aligned nonempty series required")
    if not 0 <= cost <= 1:
        raise ValueError("invalid cost")
    if any(not math.isfinite(x) for x in observed_returns + exposures):
        raise ValueError("nonfinite input")
    if any(not 0 <= x <= 1 for x in exposures):
        raise ValueError("long-only exposure")
    previous = held = 0.0
    pnl = []
    for observed, decision in zip(observed_returns, exposures):
        pnl.append(held * observed - cost * abs(held - previous))
        previous, held = held, decision
    return pnl


def metrics(returns):
    wealth = peak = 1.0
    drawdown = 0.0
    for r in returns:
        if not math.isfinite(r) or r <= -1:
            raise ValueError("invalid return")
        wealth *= 1 + r
        peak = max(peak, wealth)
        drawdown = max(drawdown, 1 - wealth / peak)
    return [wealth - 1, drawdown]


CASES = {
    "lagged": ("lagged", [0.2, -0.1, 0.3], [1, 0, 1], 0.0, [0, -0.1, 0]),
    "fees": ("lagged", [0.0, 0.1, 0.1], [1, 0, 0], 0.01, [0, 0.09, -0.01]),
    "cash": ("lagged", [0.2, -0.1, 0.3], [0, 0, 0], 0.01, [0, 0, 0]),
    "fractional": ("lagged", [0.1, 0.2, -0.1], [0.5, 0.5, 0], 0.02, [0, 0.09, -0.05]),
    "drawdown": ("metrics", [0.25, -0.2, 0.1], [0.1, 0.2]),
    "compound": ("metrics", [0.1, 0.1], [0.21, 0]),
    "start_peak": ("metrics", [-0.1, 0.2], [0.08, 0.1]),
    "missing": ("invalid", [0.1, None], [1, 1]),
}


def check(case):
    spec = CASES[case]
    kind, *args = spec
    expected = args[-1] if kind != "invalid" else "ValueError"
    start = time.monotonic()
    try:
        if kind == "lagged":
            actual = lagged_pnl(*args[:-1])
        elif kind == "metrics":
            actual = metrics(args[0])
        else:
            try:
                lagged_pnl([float("nan") if x is None else x for x in args[0]], args[1])
            except ValueError:
                actual = "ValueError"
            else:
                actual = "accepted"
        passed = (actual == expected if isinstance(expected, str) else
                  isinstance(actual, list) and len(actual) == len(expected) and
                  all(math.isclose(a, b, abs_tol=1e-12, rel_tol=1e-12)
                      for a, b in zip(actual, expected)))
    except Exception as error:
        actual = type(error).__name__
        passed = False
    return {"case": case, "fixture": "synthetic", "hypothesis": kind,
            "input_sha256": hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
            "expected": expected, "actual": actual, "passed": passed,
            "classification": "methodology verification" if passed else "failed verification",
            "elapsed_seconds": time.monotonic() - start}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=CASES, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = check(args.case)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, allow_nan=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
