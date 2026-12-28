import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree
from reference.render_demo import render_svg


class RenderTests(unittest.TestCase):
    def test_reproducible_valid_amount_free_svg(self):
        svg=render_svg('a')
        self.assertEqual(svg,render_svg('a'))
        self.assertNotEqual(svg,render_svg('b'))
        self.assertIn('LAST CONFIRMED BAR',svg)
        self.assertIn('not a TradingView screenshot',svg)
        self.assertNotRegex(svg,r'\$\s*\d')
        root=ElementTree.fromstring(svg)
        self.assertTrue(root.tag.endswith('svg'))

    def test_demo_entrypoint_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'illustration.svg'
            cmd=[sys.executable,'-m','reference.render_demo','--out',str(out)]
            result=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            old=out.read_bytes()
            self.assertTrue(ElementTree.parse(out).getroot().tag.endswith('svg'))
            self.assertNotEqual(subprocess.run(cmd,capture_output=True,text=True).returncode,0)
            self.assertEqual(out.read_bytes(),old)


if __name__=='__main__':unittest.main()
