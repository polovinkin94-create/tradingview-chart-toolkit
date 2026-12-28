"""Generate fictional dimensionless OHLC sequences from a deterministic text seed."""
from __future__ import annotations
import hashlib
import math
from .model import Bar


def scale(seed: str) -> float:
    return 1 + int.from_bytes(hashlib.sha256(seed.encode()).digest()[:2],'big') / (2**16)


def bars(seed='chart-context-demo', count=120, *, direction=1, flat=False, wave=True):
    base=scale(seed)
    step=base/500
    previous=base
    phase=(base-1)*2*math.pi
    for index in range(count):
        close=base if flat else base+direction*index*step+(base/100)*math.sin(index/6+phase) * int(wave)
        spread=0 if flat else step*(2+index%4)
        opening=close if flat else previous
        yield Bar(opening,max(close,opening)+spread,min(close,opening)-spread,close)
        previous=close
