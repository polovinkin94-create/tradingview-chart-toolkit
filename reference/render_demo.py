"""Render an amount-free SVG illustration from synthetic reference data (not a TradingView screenshot)."""
from __future__ import annotations
import argparse
from pathlib import Path
from .model import Reference,Settings
from .synthetic import bars


def render_svg(seed='chart-context-demo') -> str:
    seq=list(bars(seed,count=112))
    s=Settings(); ref=Reference(s); snapshots=[ref.update(b) for b in seq]
    last=snapshots[-1]; scenario=last.scenario
    assert scenario is not None
    ready=[x for x in snapshots if x.ready]
    first=ready[0].bar_index
    data=seq[first:]
    floor=min([b.low for b in data]+[x.lower_band for x in ready]+[scenario.lower])
    ceiling=max([b.high for b in data]+[x.upper_band for x in ready]+[scenario.upper])
    margin=(ceiling-floor)/12
    floor-=margin;ceiling+=margin
    left,top,width,height=42,96,1000,430
    x=lambda index:left+(index-first)/(scenario.horizon_index-first)*width
    y=lambda value:top+(ceiling-value)/(ceiling-floor)*height
    def points(pairs):return ' '.join(f'{x(i):.1f},{y(v):.1f}' for i,v in pairs)
    def series(key):return points((a.bar_index,getattr(a,key)) for a in ready)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="670" viewBox="0 0 1120 670" role="img" aria-labelledby="title desc">',
         '<title id="title">Chart Context Toolkit illustrative visual</title>',
         '<desc id="desc">Synthetic reference chart with price candles, moving averages, volatility channel, prior range and an illustrative scenario fan. No market observations.</desc>',
         '<rect width="1120" height="670" rx="20" fill="#101827"/>',
         '<g font-family="Arial,sans-serif">',
         '<text x="42" y="42" fill="#f4f7fb" font-size="26" font-weight="bold">CHART CONTEXT TOOLKIT</text>',
         '<text x="42" y="67" fill="#91a5bc" font-size="14">Synthetic reference illustration · not a TradingView screenshot · no price target</text>',
         f'<rect x="{left}" y="{top}" width="{width}" height="{height}" rx="8" fill="#142339" stroke="#34465f"/>']
    for k in range(1,5):
        yy=top+height*k/5
        svg.append(f'<path d="M{left} {yy}H{left+width}" stroke="#273950" stroke-width="1"/>')
    # Band fill and solid outlines; prior-window extremes remain separate.
    band_points=[(a.bar_index,a.upper_band) for a in ready]+[(a.bar_index,a.lower_band) for a in reversed(ready)]
    svg.append(f'<polygon points="{points(band_points)}" fill="#3d84ff" opacity="0.13"/>')
    for key,color,sw,dash in [('upper_band','#4e8ffa',1.2,'0'),('lower_band','#4e8ffa',1.2,'0'),('band_center','#7699ce',1,'5 5'),('prior_high','#b89df2',1.6,'5 3'),('prior_low','#b89df2',1.6,'5 3'),('fast_ema','#3bd7be',2.5,'0'),('slow_ema','#f5a65b',2.4,'0')]:
        svg.append(f'<polyline points="{series(key)}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-dasharray="{dash}" stroke-linejoin="round"/>')
    candle_width=width/(scenario.horizon_index-first)*0.48
    for i,b in enumerate(data,first):
        xx=x(i); c='#b8d2e6' if b.close>=b.open else '#75889d'
        svg.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{y(b.high):.1f}" y2="{y(b.low):.1f}" stroke="{c}" stroke-width="1.2"/>')
        yy=y(max(b.open,b.close));hh=max(1.4,abs(y(b.open)-y(b.close)))
        svg.append(f'<rect x="{xx-candle_width/2:.1f}" y="{yy:.1f}" width="{candle_width:.1f}" height="{hh:.1f}" fill="{c}" rx="0.6"/>')
    anchor=(scenario.anchor_index,scenario.anchor)
    svg.append(f'<polygon points="{points([anchor,(scenario.horizon_index,scenario.upper),(scenario.horizon_index,scenario.lower)])}" fill="#3bd7be" opacity="0.13"/>')
    for value,dash,sw in [(scenario.center,'7 5',2.5),(scenario.upper,'3 4',1.5),(scenario.lower,'3 4',1.5)]:
        svg.append(f'<polyline points="{points([anchor,(scenario.horizon_index,value)])}" fill="none" stroke="#3bd7be" stroke-dasharray="{dash}" stroke-width="{sw}"/>')
    ax=x(scenario.anchor_index)
    svg.extend([f'<line x1="{ax:.1f}" y1="{top}" x2="{ax:.1f}" y2="{top+height}" stroke="#dbe4ef" stroke-dasharray="4 4" opacity="0.7"/>',
                f'<text x="{ax-8:.1f}" y="{top+20}" text-anchor="end" fill="#dbe4ef" font-size="13">LAST CONFIRMED BAR</text>',
                f'<text x="{left+width-12}" y="{top+20}" text-anchor="end" fill="#3bd7be" font-size="13">SCENARIO</text>',
                f'<text x="{left+width-12}" y="{top+40}" text-anchor="end" fill="#91a5bc" font-size="12">illustrative endpoints</text>',
                '<text x="42" y="558" fill="#91a5bc" font-size="13">Confirmed historical bars</text>',
                '<text x="1042" y="558" text-anchor="end" fill="#91a5bc" font-size="13">Illustrative forward bars</text>'])
    for i,(color,label,dash) in enumerate([('#3bd7be','Fast trend','0'),('#f5a65b','Slow trend','0'),('#4e8ffa','Volatility band','0'),('#b89df2','Prior range','5 3'),('#3bd7be','Scenario fan','7 5')]):
        xx=42+i*204
        svg.append(f'<line x1="{xx}" x2="{xx+26}" y1="596" y2="596" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>')
        svg.append(f'<text x="{xx+34}" y="601" fill="#e1e9f3" font-size="14">{label}</text>')
    svg.extend(['<text x="42" y="639" fill="#91a5bc" font-size="13">No absolute price labels, market data, trade results, positions or performance claims.</text>','</g></svg>'])
    return '\n'.join(svg)+'\n'


def main():
    parser=argparse.ArgumentParser(description='Write a synthetic, amount-free SVG visual guide locally.')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--seed',default='chart-context-demo')
    args=parser.parse_args()
    with args.out.open('x',encoding='utf-8') as writer:writer.write(render_svg(args.seed))
    print('Synthetic illustration written; no market data or financial values displayed.')


if __name__=='__main__':main()
