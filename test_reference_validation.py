import math, random, statistics, unittest
from reference_validation import nav_metrics,valid_cusip,valid_isin

class ReferenceTests(unittest.TestCase):
    def test_checksum_synthetic(self):
        # All identifiers below are generated fictional syntax fixtures.
        for prefix in ('ZZZZZZZZ','12345678','00000000','A1B2C3D4','ZZZZZZZ@'):
            accepted=[prefix+str(n) for n in range(10) if valid_cusip(prefix+str(n))]
            self.assertEqual(len(accepted),1)
        for prefix in ('ZZZZZZZZZZZ','ZZ123456789','ZZABC123456'):
            accepted=[prefix+str(n) for n in range(10) if valid_isin(prefix+str(n))]
            self.assertEqual(len(accepted),1)
        self.assertFalse(valid_cusip(None));self.assertFalse(valid_isin('ZZ123'))
    def test_nav_hand_checks(self):
        r=nav_metrics([100,80,100,110],[0,0,0])
        self.assertAlmostEqual(r['total_return'],.1)
        self.assertAlmostEqual(r['max_drawdown'],.2)
        self.assertIsNone(nav_metrics([100,100,100])['annualized_sharpe'])
        self.assertAlmostEqual(nav_metrics([100,110,121])['total_return'],.21)
    def test_independent_seeded_float_crosscheck(self):
        rng=random.Random(1701)
        for _ in range(256):
            v=[100.0]
            for j in range(12):v.append(v[-1]*(1+rng.uniform(-.12,.12)))
            rf=[rng.uniform(0,.0003) for _ in range(12)]
            r=nav_metrics(v,rf)
            x=[b/a-1-f for a,b,f in zip(v,v[1:],rf)]
            self.assertAlmostEqual(r['annualized_sharpe'],math.sqrt(252)*statistics.mean(x)/statistics.stdev(x),places=11)
            self.assertAlmostEqual(r['max_drawdown'],max(1-a/max(v[:i+1]) for i,a in enumerate(v)),places=12)
    def test_invalid(self):
        for v in ([1,2],[1,0,2],[1,float('nan'),2]):
            with self.assertRaises(ValueError):nav_metrics(v)
        with self.assertRaises(ValueError):nav_metrics([1,2,3],[0])
        with self.assertRaises(ValueError):nav_metrics([1,2,3],periods_per_year=0)
if __name__=='__main__':unittest.main()
