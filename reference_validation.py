"""Portable, synthetic-data-safe financial research validation primitives.

No vendor feeds, strategy parameters, credentials, private inputs or network
access. Identifier checks are syntax/checksum only, never ownership proof.
"""
from decimal import Decimal, localcontext
import math
import re


def valid_cusip(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Z0-9*@#]{8}[0-9]', value):
        return False
    def code(c):
        return int(c) if c.isdigit() else ord(c)-55 if c.isalpha() else {'*':36,'@':37,'#':38}[c]
    digits = [code(c)*(1+i%2) for i,c in enumerate(value[:8])]
    return (10-sum(divmod(x,10)[0]+divmod(x,10)[1] for x in digits)%10)%10 == int(value[-1])


def valid_isin(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Z]{2}[A-Z0-9]{9}[0-9]',value):
        return False
    digits=''.join(str(ord(c)-55) if c.isalpha() else c for c in value)
    return sum((2*int(c)-9 if int(c)>4 else 2*int(c)) if i%2 else int(c)
               for i,c in enumerate(reversed(digits)))%10==0


def nav_metrics(nav, risk_free=None, periods_per_year=252):
    """Independent high-precision reference from aligned, positive daily NAVs.

    Caller must supply an initial anchor and validate actual calendar/clock.
    Returns total return, max drawdown and sample-volatility annualized excess
    Sharpe (None for effectively constant excess returns). No economic gate.
    """
    if type(periods_per_year) is not int or periods_per_year <=0:
        raise ValueError('positive integer annualization frequency required')
    with localcontext() as ctx:
        ctx.prec=50
        v=[Decimal(str(x)) for x in nav]
        if len(v)<3 or any(not x.is_finite() or x<=0 for x in v):
            raise ValueError('positive finite NAV and initial anchor required')
        r=[b/a-1 for a,b in zip(v,v[1:])]
        rf=[Decimal(0)]*len(r) if risk_free is None else [Decimal(str(x)) for x in risk_free]
        if len(rf)!=len(r) or any(not x.is_finite() for x in rf):
            raise ValueError('invalid risk-free alignment')
        excess=[a-b for a,b in zip(r,rf)];mean=sum(excess)/len(excess)
        sigma=(sum((x-mean)**2 for x in excess)/(len(excess)-1)).sqrt()
        peak=v[0];dd=Decimal(0)
        for x in v:
            peak=max(peak,x);dd=max(dd,1-x/peak)
        return {'total_return':float(v[-1]/v[0]-1), 'max_drawdown':float(dd),
                'annualized_sharpe':None if sigma<=Decimal('1e-15') else float(Decimal(periods_per_year).sqrt()*mean/sigma)}
