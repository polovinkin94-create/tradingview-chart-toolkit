import math
import unittest
from dataclasses import replace
from statistics import fmean, pstdev
from reference.model import Bar, Reference, Settings, ema, regression_slope, true_range
from reference.synthetic import bars, scale


def replay(seq, settings=Settings(), standard=True):
    ref=Reference(settings,standard_chart=standard)
    return ref,[ref.update(bar) for bar in seq]


class CalculationTests(unittest.TestCase):
    def test_defaults_and_bounded_horizon(self):
        s=Settings()
        self.assertGreaterEqual(s.warmup,max(s.slow,s.band,s.prior_range+1,s.atr,s.slope))
        for settings in ({'fast':s.slow},{'slow':2},{'horizon':0},{'horizon':101},{'band_width':0},
                         {'scenario_width':float('inf')},{'slope':True},{'prior_range':301}):
            with self.subTest(settings=settings),self.assertRaises(ValueError):Settings(**settings)

    def test_warmup_has_no_output_until_contiguous_window(self):
        s=Settings()
        _,snapshots=replay(bars(count=s.warmup+2),s)
        self.assertTrue(all(not x.ready and x.scenario is None for x in snapshots[:s.warmup-1]))
        self.assertTrue(all(x.ready for x in snapshots[s.warmup-1:]))

    def test_linear_slope_and_exact_endpoint_relationship(self):
        for direction in (-1,1):
            seq=list(bars('linear',count=70,direction=direction,wave=False)); s=Settings()
            ref,snapshots=replay(seq,s); x=snapshots[-1]; sc=x.scenario
            expected=seq[-1].close-seq[-2].close
            self.assertTrue(x.ready); self.assertIsNotNone(sc)
            self.assertAlmostEqual(x.slope,expected,places=12)
            self.assertEqual(sc.anchor,seq[-1].close)
            self.assertEqual(sc.anchor_index,len(seq)-1)
            self.assertEqual(sc.horizon_index-sc.anchor_index,s.horizon)
            self.assertAlmostEqual(sc.center,sc.anchor+expected*s.horizon,places=12)
            self.assertAlmostEqual(sc.radius,s.scenario_width*x.atr*math.sqrt(s.horizon),places=12)
            self.assertAlmostEqual(sc.upper-sc.center,sc.center-sc.lower,places=12)
            self.assertLess(sc.lower,sc.center); self.assertLess(sc.center,sc.upper)

    def test_ema_and_volatility_descriptive_windows(self):
        seq=list(bars('layers')); s=Settings(); _,out=replay(seq,s); x=out[-1]
        by_window=lambda n:[b.close for b in seq[-n:]]
        self.assertAlmostEqual(x.band_center,fmean(by_window(s.band)),places=12)
        self.assertAlmostEqual(x.upper_band-x.band_center,s.band_width*pstdev(by_window(s.band)),places=12)
        self.assertAlmostEqual(x.band_center-x.lower_band,x.upper_band-x.band_center,places=12)
        for length,key in [(s.fast,'fast_ema'),(s.slow,'slow_ema')]:
            alpha=2/(length+1)
            # Closed-form weighted EMA, independent from streaming recurrence.
            expected=(1-alpha)**(len(seq)-1)*seq[0].close+sum(alpha*(1-alpha)**(len(seq)-1-i)*b.close for i,b in enumerate(seq[1:],1))
            self.assertAlmostEqual(getattr(x,key),expected,places=12)

    def test_prior_range_excludes_anchor_high_and_low(self):
        seq=list(bars('range')); s=Settings(); _,out=replay(seq,s); last=seq[-1]
        extreme=replace(last,high=last.high+abs(last.high),low=last.low-abs(last.low))
        _,other=replay([*seq[:-1],extreme],s)
        prior=seq[-s.prior_range-1:-1]
        self.assertEqual(out[-1].prior_high,max(b.high for b in prior))
        self.assertEqual(out[-1].prior_low,min(b.low for b in prior))
        self.assertEqual(other[-1].prior_high,out[-1].prior_high)
        self.assertEqual(other[-1].prior_low,out[-1].prior_low)
        self.assertGreater(other[-1].atr,out[-1].atr)

    def test_wilder_true_range_seed_and_recurrence_with_gap(self):
        seq=list(bars('atr')); s=Settings(); ref,out=replay(seq,s)
        tr=[true_range(b,seq[i-1].close if i else None) for i,b in enumerate(seq)]
        expected=fmean(tr[:s.atr])
        for value in tr[s.atr:]: expected=(expected*(s.atr-1)+value)/s.atr
        self.assertAlmostEqual(out[-1].atr,expected,places=12)
        prev=seq[-1].close
        scale_factor=abs(prev)/2
        gap=Bar(prev+scale_factor,prev+scale_factor,prev+scale_factor,prev+scale_factor)
        self.assertAlmostEqual(true_range(gap,prev),scale_factor,places=12)
        next_snap=ref.update(gap)
        self.assertAlmostEqual(next_snap.atr,(expected*(s.atr-1)+scale_factor)/s.atr,places=12)

    def test_flat_series_suppresses_scenario_only(self):
        _,out=replay(bars('flat',flat=True))
        x=out[-1]
        self.assertTrue(x.ready)
        self.assertEqual(x.atr,0)
        self.assertEqual(x.slope,0)
        self.assertIsNone(x.scenario)
        self.assertEqual(x.upper_band,x.lower_band)

    def test_nonstandard_chart_remains_hidden(self):
        _,out=replay(bars(),standard=False)
        self.assertTrue(all(not x.ready and x.scenario is None for x in out))

    def test_unconfirmed_updates_do_not_mutate_anchor_or_history(self):
        seq=list(bars('live'));ref,out=replay(seq[:-1]);before=out[-1]
        opening=seq[-1]; volatile=replace(opening,high=opening.high+abs(opening.high),close=opening.high)
        self.assertEqual(ref.update(volatile,confirmed=False),before)
        self.assertEqual(ref.update(opening,confirmed=False),before)
        self.assertEqual(ref.index,before.bar_index)
        confirmed=ref.update(opening)
        self.assertEqual(confirmed.bar_index,before.bar_index+1)
        self.assertEqual(replay(seq)[1][-1],confirmed)

    def test_future_suffix_cannot_change_any_earlier_snapshot(self):
        seq=list(bars('causal')); prefix=seq[:75]
        _,expected=replay(prefix)
        _,extended=replay(seq)
        self.assertEqual(extended[:len(prefix)],expected)
        # Extreme future bars must also leave every previous snapshot unchanged.
        suffix=[Bar(b.open*7,b.high*7,b.low*7,b.close*7) for b in seq[len(prefix):]]
        self.assertEqual(replay([*prefix,*suffix])[1][:len(prefix)],expected)

    def test_invalid_bar_resets_all_state_and_fresh_warmup(self):
        seq=list(bars('reset'));s=Settings();ref,out=replay(seq,s); self.assertTrue(out[-1].ready)
        self.assertFalse(ref.update(None).ready)
        _,fresh=replay(seq,s)
        again=[ref.update(b) for b in seq]
        self.assertTrue(all(not x.ready for x in again[:s.warmup-1]))
        for key in ('fast_ema','slow_ema','atr','prior_high','prior_low','slope'):
            self.assertEqual(getattr(again[-1],key),getattr(fresh[-1],key))
        self.assertEqual(again[-1].scenario.center,fresh[-1].scenario.center)

    def test_invalid_ohlc_guard(self):
        b=list(bars(count=1))[0]
        for bad in (replace(b,high=b.low-abs(b.low)),replace(b,close=b.high+abs(b.high)),replace(b,open=float('nan')),replace(b,low=float('-inf'))):
            self.assertFalse(bad.valid())
            ref=Reference(); self.assertFalse(ref.update(bad).ready); self.assertEqual(ref.run,0)

    def test_scale_invariance_and_negative_prices_not_clipped(self):
        seq=list(bars('scale')); s=Settings(); base=replay(seq,s)[1][-1]
        k=scale('multiplicative')
        adjusted=[Bar(b.open*k,b.high*k,b.low*k,b.close*k) for b in seq]
        other=replay(adjusted,s)[1][-1]
        for key in ('fast_ema','slow_ema','upper_band','lower_band','prior_high','prior_low','atr','slope'):
            self.assertAlmostEqual(getattr(other,key),getattr(base,key)*k,places=11)
        self.assertAlmostEqual(other.scenario.center,base.scenario.center*k,places=11)
        negative=[Bar(b.open-3,b.high-3,b.low-3,b.close-3) for b in seq]
        shifted=replay(negative,s)[1][-1]
        self.assertAlmostEqual(shifted.scenario.center,base.scenario.center-3,places=11)
        self.assertLess(shifted.scenario.center,0)

    def test_synthetic_generator_reproducible(self):
        self.assertEqual(list(bars('a')),list(bars('a')))
        self.assertNotEqual(list(bars('a')),list(bars('b')))


if __name__=='__main__':unittest.main()
