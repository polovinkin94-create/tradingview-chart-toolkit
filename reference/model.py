"""Causal OHLC reference for the Pine visual toolkit, not a Pine compiler or trading engine."""
from __future__ import annotations

from dataclasses import dataclass
from math import fsum, isfinite, sqrt
from statistics import fmean, pstdev


@dataclass(frozen=True)
class Settings:
    fast: int = 12
    slow: int = 32
    band: int = 24
    band_width: float = 2.0
    prior_range: int = 30
    atr: int = 14
    slope: int = 24
    horizon: int = 12
    scenario_width: float = 1.5

    def __post_init__(self):
        for name in ('fast', 'slow', 'band', 'prior_range', 'atr', 'slope'):
            value = getattr(self, name)
            if type(value) is not int or not 2 <= value <= 300:
                raise ValueError(f'invalid window: {name}')
        if self.slow < 3 or self.fast >= self.slow:
            raise ValueError('fast window must be shorter than slow')
        if type(self.horizon) is not int or not 1 <= self.horizon <= 100:
            raise ValueError('invalid projection horizon')
        for value in (self.band_width, self.scenario_width):
            if isinstance(value, bool) or not isfinite(value) or not 0.25 <= value <= 5:
                raise ValueError('invalid visual width')

    @property
    def warmup(self) -> int:
        return max(self.slow, self.band, self.prior_range + 1, self.atr, self.slope)


@dataclass(frozen=True)
class Bar:
    open: float
    high: float
    low: float
    close: float

    def valid(self) -> bool:
        return (all(isinstance(x, (int, float)) and not isinstance(x,bool) and isfinite(x) for x in
                    (self.open,self.high,self.low,self.close))
                and self.high >= max(self.open,self.close) and self.low <= min(self.open,self.close))


@dataclass(frozen=True)
class Scenario:
    anchor_index: int
    anchor: float
    horizon_index: int
    center: float
    upper: float
    lower: float
    radius: float


@dataclass(frozen=True)
class Snapshot:
    bar_index: int
    valid_run: int
    ready: bool
    fast_ema: float | None = None
    slow_ema: float | None = None
    band_center: float | None = None
    upper_band: float | None = None
    lower_band: float | None = None
    prior_high: float | None = None
    prior_low: float | None = None
    atr: float | None = None
    slope: float | None = None
    scenario: Scenario | None = None


def regression_slope(values: list[float]) -> float:
    if len(values) < 2:
        raise ValueError('regression needs at least two observations')
    x_mean = (len(values)-1) / 2
    y_mean = fmean(values)
    return fsum((i-x_mean)*(y-y_mean) for i,y in enumerate(values)) / fsum((i-x_mean)**2 for i in range(len(values)))


def true_range(bar: Bar, previous_close: float | None) -> float:
    return bar.high-bar.low if previous_close is None else max(bar.high-bar.low,abs(bar.high-previous_close),abs(bar.low-previous_close))


def ema(previous: float | None, close: float, length: int) -> float:
    return close if previous is None else previous + 2/(length+1)*(close-previous)


class Reference:
    """Consumes confirmed bars once. Unconfirmed updates return only the last committed snapshot."""
    def __init__(self, settings: Settings = Settings(), *, standard_chart: bool = True):
        self.settings=settings
        self.standard_chart=standard_chart
        self.index=-1
        self.valid_bars: list[Bar] = []
        self.tr_values: list[float] = []
        self.fast_ema: float | None = None
        self.slow_ema: float | None = None
        self.atr_value: float | None = None
        self.run=0
        self.last=Snapshot(-1,0,False)

    def update(self, bar: Bar | None, *, confirmed: bool = True) -> Snapshot:
        if not confirmed:
            return self.last
        self.index += 1
        if bar is None or not bar.valid():
            self.valid_bars.clear(); self.tr_values.clear()
            self.fast_ema=self.slow_ema=self.atr_value=None
            self.run=0
            self.last=Snapshot(self.index,0,False)
            return self.last
        s=self.settings
        previous=self.valid_bars[-1].close if self.valid_bars else None
        tr=true_range(bar,previous)
        self.run += 1
        self.valid_bars.append(bar); self.tr_values.append(tr)
        # Preserve only the history needed by current rolling windows.
        self.valid_bars=self.valid_bars[-s.warmup:]
        self.tr_values=self.tr_values[-s.atr:]
        self.fast_ema=ema(self.fast_ema,bar.close,s.fast)
        self.slow_ema=ema(self.slow_ema,bar.close,s.slow)
        if self.run >= s.atr:
            self.atr_value=fmean(self.tr_values) if self.atr_value is None else (self.atr_value*(s.atr-1)+tr)/s.atr
        if self.run < s.warmup or not self.standard_chart:
            self.last=Snapshot(self.index,self.run,False)
            return self.last
        window=self.valid_bars
        band=[b.close for b in window[-s.band:]]
        center=fmean(band); deviation=pstdev(band)
        prior=window[-s.prior_range-1:-1]
        slope=regression_slope([b.close for b in window[-s.slope:]])
        assert self.fast_ema is not None and self.slow_ema is not None and self.atr_value is not None
        scenario=None
        if self.atr_value>0:
            endpoint=bar.close+slope*s.horizon
            radius=s.scenario_width*self.atr_value*sqrt(s.horizon)
            scenario=Scenario(self.index,bar.close,self.index+s.horizon,endpoint,endpoint+radius,endpoint-radius,radius)
        self.last=Snapshot(self.index,self.run,True,self.fast_ema,self.slow_ema,center,center+s.band_width*deviation,
                           center-s.band_width*deviation,max(b.high for b in prior),min(b.low for b in prior),self.atr_value,slope,scenario)
        return self.last
