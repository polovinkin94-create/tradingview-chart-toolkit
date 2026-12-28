"""Static source-contract checks; not a substitute for TradingView compilation."""
import re
import unittest
from pathlib import Path
from reference.model import Settings

SOURCE=(Path(__file__).resolve().parents[1]/'pine'/'chart_toolkit.pine').read_text(encoding='utf-8')
CODE='\n'.join(line for line in SOURCE.splitlines() if not line.lstrip().startswith('//'))


class PineContractTests(unittest.TestCase):
    def test_version_and_visual_only(self):
        self.assertTrue(SOURCE.startswith('//@version=6\n'))
        self.assertRegex(CODE,r'indicator\(')
        for token in (r'\bstrategy\s*\(',r'\bstrategy\.',r'\balert\s*\(',r'\balertcondition\s*\(',r'\brequest\.',r'\bimport\s+',r'\bvarip\b',r'lookahead_',r'\boffset\s*=\s*-'):
            self.assertNotRegex(CODE,token)

    def test_confirmed_standard_chart_and_prior_structure(self):
        self.assertIn('chart.is_standard',CODE)
        self.assertIn('barstate.isconfirmed ? ready : ready[1]',CODE)
        self.assertIn('barstate.isconfirmed ? seriesValue : seriesValue[1]',CODE)
        self.assertIn('barstate.isconfirmed ? bar_index : bar_index - 1',CODE)
        self.assertIn('ta.highest(validHigh, rangeLen)[1]',CODE)
        self.assertIn('ta.lowest(validLow, rangeLen)[1]',CODE)
        self.assertIn('validRun >= warmup',CODE)
        self.assertIn('visibleATR > 0',CODE)

    def test_drawing_resources_and_scenario_formula_contract(self):
        self.assertEqual(len(re.findall(r'\bline\.new\s*\(',CODE)),3)
        self.assertEqual(len(re.findall(r'\blinefill\.new\s*\(',CODE)),1)
        self.assertIn('max_lines_count=3',CODE)
        self.assertIn('anchor + visibleSlope * horizon',CODE)
        self.assertIn('scenarioWidth * visibleATR * math.sqrt(horizon)',CODE)
        self.assertIn('anchorIndex + horizon',CODE)
        self.assertIn('maxval=100',CODE)
        self.assertIn('if barstate.islast',CODE)
        self.assertIn('line.set_xy2(centerLine, horizonIndex, centerEnd)',CODE)
        self.assertIn('linefill.set_color(scenarioFill, color.new(scenarioColor, 100))',CODE)

    def test_defaults_match_reference(self):
        defaults=Settings()
        names={'fastLen':'fast','slowLen':'slow','bandLen':'band','rangeLen':'prior_range','atrLen':'atr','slopeLen':'slope','horizon':'horizon','bandWidth':'band_width','scenarioWidth':'scenario_width'}
        for pine,ref in names.items():
            m=re.search(rf'\b{pine}\s*=\s*input\.(?:int|float)\(([^,]+),',CODE)
            self.assertIsNotNone(m,pine)
            self.assertEqual(float(m.group(1)),float(getattr(defaults,ref)))


if __name__=='__main__':unittest.main()
