"""Seeded synthetic cash-account execution QA, no market data or credentials."""
import argparse
import hashlib
import json
import math
import random
from fractions import Fraction
from pathlib import Path

SHARDS = 8
CASES = 512

def cases(shard):
    if not 0 <= shard < SHARDS:
        raise ValueError("invalid shard")
    rng = random.Random(20261226 + shard)
    for i in range(CASES):
        names = [f"S{j}" for j in range(1 + rng.randrange(12))]
        yield {
            "cash": rng.randrange(100_000),
            "prices": {n: rng.randrange(1, 500) for n in names},
            "shares": {n: rng.randrange(1, 100) for n in names if rng.randrange(2)},
            "requests": {n: rng.choice([-1, 1]) * rng.randrange(1, 100) for n in names},
            "caps": {n: rng.randrange(0, 40_000) for n in names},
            "tradable": [n for n in names if rng.randrange(5)],
            "fee_bps": rng.choice([0, 1, 5, 10, 25, 100]),
            "id": f"{shard}:{i}"
        }

def oracle(c):
    """Rational arithmetic: sale proceeds stay locked; indivisible shares."""
    rate = Fraction(c["fee_bps"], 10000)
    cash = Fraction(c["cash"])
    qty = {}
    for n, q in c["requests"].items():
        p = c["prices"][n]
        allowed = min(abs(q), c["caps"][n] // p) if n in c["tradable"] else 0
        qty[n] = min(c["shares"].get(n, 0), allowed) * -1 if q < 0 else allowed
    demand = sum(qty[n] * c["prices"][n] * (1 + rate) for n in qty if qty[n] > 0)
    funding = min(Fraction(1), cash / demand) if demand else Fraction(1)
    qty = {n: math.floor(q * funding) if q > 0 else q for n, q in qty.items()}
    fees = sum(abs(q) * c["prices"][n] * rate for n, q in qty.items())
    credit = {n: -q * c["prices"][n] * (1-rate) for n,q in qty.items() if q < 0}
    cash -= sum(q * c["prices"][n] * (1+rate) for n,q in qty.items() if q > 0)
    holdings = {n: c["shares"].get(n, 0)+q for n,q in qty.items()}
    holdings = {n:q for n,q in holdings.items() if q}
    return {"cash": cash, "shares": holdings, "credit": credit, "fees": fees, "fills": qty}

def float_reference(c):
    """Separate procedural floating reference used by public fixture runner."""
    cash = float(c["cash"])
    rate = c["fee_bps"]/10000
    shares = dict(c["shares"])
    buys, fills, locked = [], {}, {}
    fees = 0.0
    for n, q in c["requests"].items():
        p = c["prices"][n]
        limit = min(abs(q), int(c["caps"][n]/p)) if n in c["tradable"] else 0
        if q < 0:
            take = min(limit, shares.get(n, 0))
            fills[n] = -take
            if take:
                shares[n] -= take
                fees += take*p*rate
                locked[n] = take*p*(1-rate)
        else:
            buys.append((n, limit, p))
    total = sum(q*p*(1+rate) for _,q,p in buys)
    scale = min(1.0, cash/total) if total else 1.0
    for n,q,p in buys:
        take = math.floor(q*scale+1e-12)
        fills[n] = take
        cash -= take*p*(1+rate)
        fees += take*p*rate
        shares[n] = shares.get(n,0)+take
    return {"cash":cash,"shares":{n:q for n,q in shares.items() if q},
            "credit":locked,"fees":fees,"fills":fills}

def validate(c, actual):
    expected = oracle(c)
    for field in ("shares","fills"):
        if actual[field] != expected[field]:
            raise AssertionError(f'{c["id"]}: {field} differs')
    if actual["credit"].keys() != expected["credit"].keys():
        raise AssertionError(f'{c["id"]}: settlement identities differ')
    errors = [abs(float(expected[k])-actual[k]) for k in ("cash","fees")]
    errors.extend(abs(float(v)-actual["credit"][k]) for k,v in expected["credit"].items())
    before = c["cash"] + sum(c["prices"][n]*q for n,q in c["shares"].items())
    after = actual["cash"] + sum(actual["credit"].values()) + sum(c["prices"][n]*q for n,q in actual["shares"].items())
    errors.append(abs(before-after-actual["fees"]))
    if actual["cash"] < -1e-8 or max(errors) > 1e-8:
        raise AssertionError(f'{c["id"]}: cash/NAV reconciliation')
    return max(errors)

def audit(shard):
    checksum = hashlib.sha256()
    maxerr = 0.0
    for c in cases(shard):
        checksum.update(json.dumps(c,sort_keys=True).encode())
        maxerr = max(maxerr,validate(c,float_reference(c)))
    return {"shard":shard,"count":CASES,"max_abs_error":maxerr,
            "synthetic_input_sha256":checksum.hexdigest(),"passed":True}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--shard", type=int, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result = audit(args.shard)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
