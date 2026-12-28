"""Offline close-only validation of the Federal Reserve's daily index, not OHLC."""
import csv
from datetime import date
from math import isclose, isfinite
from pathlib import Path
import argparse
from statistics import fmean, pstdev

from reference.model import Settings, regression_slope, ema


def load_observations(path: Path):
    result = []
    missing = 0
    previous = None
    with path.open(newline='', encoding='utf-8-sig') as source:
        rows = csv.DictReader(source)
        if rows.fieldnames != ['observation_date', 'DTWEXBGS']:
            raise ValueError('Expected official FRED DTWEXBGS CSV schema.')
        for row in rows:
            day = date.fromisoformat(row['observation_date'])
            if previous is not None and day <= previous:
                raise ValueError('Dates must be unique and chronological.')
            previous = day
            if row['DTWEXBGS'] in ('', '.'):
                missing += 1
                continue
            close = float(row['DTWEXBGS'])
            if not isfinite(close):
                raise ValueError('Nonfinite observation.')
            result.append((day, close))
    return result, missing


def snapshots(values, s=Settings()):
    fast = slow = None
    out = []
    for i, close in enumerate(values):
        fast = ema(fast, close, s.fast)
        slow = ema(slow, close, s.slow)
        if i + 1 < s.warmup:
            out.append(None)
            continue
        band = values[i + 1 - s.band:i + 1]
        center = fmean(band)
        d = pstdev(band) * s.band_width
        slope = regression_slope(values[i + 1 - s.slope:i + 1])
        out.append((fast, slow, center-d, center, center+d, slope, close+slope*s.horizon))
    return out


def validate(path):
    observations, missing = load_observations(path)
    values = [v for _, v in observations]
    s = Settings()
    if len(values) < s.warmup + s.horizon:
        raise ValueError('Insufficient observed values to exercise projection.')
    full = snapshots(values, s)
    checks = 0
    for end in range(s.warmup, len(values)+1):
        if full[end-1] != snapshots(values[:end], s)[-1]:
            raise ValueError('Prefix invariance failed.')
        _, _, lower, band_center, upper, slope, projected = full[end-1]
        if not (lower <= band_center <= upper and isclose(upper-band_center, band_center-lower)
                and isclose(projected-values[end-1], slope*s.horizon, abs_tol=1e-10)):
            raise ValueError('Band symmetry or center projection failed.')
        checks += 1
    return len(values), missing, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    args=parser.parse_args()
    observations, missing, checks = validate(args.csv)
    print(f'Observed daily index values: {observations}; explicit missing entries skipped: {missing}')
    print(f'Completed prefix, band, and scenario-center checks: {checks}; result: PASS')
    print('OHLC-only range, ATR, and scenario radius: not assessed by this source; synthetic tests cover those controls.')


if __name__=='__main__':
    main()
