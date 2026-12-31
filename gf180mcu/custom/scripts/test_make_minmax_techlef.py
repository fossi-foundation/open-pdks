#!/usr/bin/env python3

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('make_minmax_techlef.py')

VENDOR_LEF = """VERSION 5.7 ;
BUSBITCHARS "[]" ;
DIVIDERCHAR "/" ;

UNITS
    DATABASE MICRONS 2000  ;
    CAPACITANCE PICOFARADS 1 ;
    RESISTANCE OHMS 1 ;
END UNITS

LAYER Poly2
    TYPE MASTERSLICE ;
END Poly2

LAYER Metal1
    TYPE ROUTING ;
    WIDTH 0.230 ;
    CAPACITANCE CPERSQDIST 0.0000394 ;
    RESISTANCE RPERSQ 0.090000 ;
END Metal1

LAYER Via1
  TYPE CUT ;
  WIDTH   0.26 ;
  ARRAYSPACING CUTSPACING 0.36 ARRAYCUTS 4 SPACING 0.36 ;
END Via1

LAYER Metal2
    TYPE ROUTING ;
    WIDTH 0.280 ;
    CAPACITANCE CPERSQDIST 0.0000394 ;
    RESISTANCE RPERSQ 0.090000 ;
END Metal2

LAYER Via2
  TYPE CUT ;
  WIDTH   0.26 ;
  ARRAYSPACING CUTSPACING 0.36 ARRAYCUTS 4 SPACING 0.36 ;
END Via2

LAYER Metal3
    TYPE ROUTING ;
    WIDTH 0.280 ;
    CAPACITANCE CPERSQDIST 0.0000394 ;
    RESISTANCE RPERSQ 0.090000 ;
END Metal3

LAYER Via3
  TYPE CUT ;
  WIDTH   0.26 ;
  ARRAYSPACING CUTSPACING 0.36 ARRAYCUTS 4 SPACING 0.36 ;
END Via3

LAYER Metal4
    TYPE ROUTING ;
    WIDTH 0.280 ;
    CAPACITANCE CPERSQDIST 0.0000394 ;
    RESISTANCE RPERSQ 0.090000 ;
END Metal4

LAYER Via4
  TYPE CUT ;
  WIDTH   0.26 ;
  ARRAYSPACING CUTSPACING 0.36 ARRAYCUTS 4 SPACING 0.36 ;
END Via4

LAYER Metal5
    TYPE ROUTING ;
    WIDTH 0.440 ;
    RESISTANCE RPERSQ 0.04000 ;
    CAPACITANCE CPERSQDIST 0.0000394 ;
END Metal5

END LIBRARY
"""

LAYER_RE = re.compile(r'^LAYER (\S+)')
CAP_RE = re.compile(r'CAPACITANCE CPERSQDIST ([0-9.]+)')
RES_RE = re.compile(r'RESISTANCE RPERSQ ([0-9.]+)')
VIA_RES_RE = re.compile(r'^  RESISTANCE ([0-9.]+) ;$')


def parse_techlef(text):
    layers = {}
    curlayer = None
    for line in text.splitlines():
        match = LAYER_RE.match(line)
        if match:
            curlayer = match.group(1)
            layers[curlayer] = {'cap': [], 'res': [], 'via_res': []}
            continue
        if curlayer is None:
            continue
        match = CAP_RE.search(line)
        if match:
            layers[curlayer]['cap'].append(match.group(1))
        match = RES_RE.search(line)
        if match:
            layers[curlayer]['res'].append(match.group(1))
        match = VIA_RES_RE.match(line)
        if match:
            layers[curlayer]['via_res'].append(match.group(1))
    return layers


class MakeMinMaxTechlefTest(unittest.TestCase):

    def run_script(self, variant, lib='7t5v0'):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        root = Path(tmpdir.name)
        tlefdir = root / variant / 'libs.ref' / ('gf180mcu_fd_sc_mcu' + lib) / 'techlef'
        tlefdir.mkdir(parents=True)
        tlefbase = 'gf180mcu_fd_sc_mcu' + lib + '__'
        (tlefdir / (tlefbase + 'nom.tlef')).write_text(VENDOR_LEF)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), '-std_format',
             '-variant=' + variant, '-library=' + lib],
            cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        corners = {}
        for corner in ('nom', 'min', 'max'):
            path = tlefdir / (tlefbase + corner + '.tlef')
            self.assertTrue(path.exists(), 'missing ' + path.name)
            corners[corner] = parse_techlef(path.read_text())
        return corners

    def test_gf180mcuD_capacitance_per_corner(self):
        corners = self.run_script('gf180mcuD')
        expected = {
            'nom': {'Metal1': '0.0004', 'Metal2': '0.0003', 'Metal3': '0.00028',
                    'Metal4': '0.000277', 'Metal5': '0.000152'},
            'min': {'Metal1': '0.000388', 'Metal2': '0.000279', 'Metal3': '0.000263',
                    'Metal4': '0.000255', 'Metal5': '0.000145'},
            'max': {'Metal1': '0.000446', 'Metal2': '0.000309', 'Metal3': '0.000288',
                    'Metal4': '0.000278', 'Metal5': '0.000159'},
        }
        for corner, values in expected.items():
            for layer, value in values.items():
                self.assertEqual(corners[corner][layer]['cap'], [value],
                                 corner + ' ' + layer)

    def test_gf180mcuD_resistance_rewritten(self):
        corners = self.run_script('gf180mcuD')
        expected_r = {
            'nom': {'Metal1': '0.090', 'Metal5': '0.060'},
            'min': {'Metal1': '0.076', 'Metal5': '0.050'},
            'max': {'Metal1': '0.104', 'Metal5': '0.070'},
        }
        expected_via = {'nom': '4.5', 'min': '0.0', 'max': '15.0'}
        for corner in ('nom', 'min', 'max'):
            for layer, value in expected_r[corner].items():
                self.assertEqual(corners[corner][layer]['res'], [value],
                                 corner + ' ' + layer)
            for via in ('Via1', 'Via2', 'Via3', 'Via4'):
                self.assertEqual(corners[corner][via]['via_res'],
                                 [expected_via[corner]], corner + ' ' + via)
            self.assertEqual(corners[corner]['Poly2']['cap'], [])
            self.assertEqual(corners[corner]['Poly2']['res'], [])

    def test_gf180mcuC_keeps_vendor_minmax_and_nom_metal5(self):
        corners = self.run_script('gf180mcuC')
        expected_nom = {'Metal1': '0.0004', 'Metal2': '0.0003', 'Metal3': '0.00028',
                        'Metal4': '0.000277', 'Metal5': '0.000174'}
        for layer, value in expected_nom.items():
            self.assertEqual(corners['nom'][layer]['cap'], [value], layer)
        for corner in ('min', 'max'):
            for layer in ('Metal1', 'Metal2', 'Metal3', 'Metal4', 'Metal5'):
                self.assertEqual(corners[corner][layer]['cap'], ['0.0000394'],
                                 corner + ' ' + layer)

    def test_gf180mcuA_no_minmax_values(self):
        corners = self.run_script('gf180mcuA')
        self.assertEqual(corners['nom']['Metal3']['cap'], ['0.00028'])
        for corner in ('min', 'max'):
            self.assertEqual(corners[corner]['Metal1']['cap'], ['0.0000394'])


if __name__ == '__main__':
    unittest.main()
