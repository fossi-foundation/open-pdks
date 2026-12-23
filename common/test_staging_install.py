#!/usr/bin/env python3
#
# Regression tests for staging_install.py.  Run with:
#
#     python3 -m unittest common/test_staging_install.py
#
# from the top of the open_pdks source tree.

import gzip
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import staging_install


class FilterRecursiveTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.stagingdir = os.path.join(self.tmp.name, 'staging', 'sky130A')
        self.finaldir = os.path.join(self.tmp.name, 'final', 'sky130A')
        self.tooldir = os.path.join(self.stagingdir, 'libs.tech', 'klayout')
        os.makedirs(os.path.join(self.tooldir, 'testing'))

    def tearDown(self):
        self.tmp.cleanup()

    def run_filter(self):
        return staging_install.filter_recursive(self.tooldir,
                self.stagingdir, self.finaldir)

    def test_gzip_file_is_left_untouched(self):
        # A gzip stream is not valid UTF-8 and must survive the
        # path substitution pass byte for byte.
        gzpath = os.path.join(self.tooldir, 'testing', 'cell.gds.gz')
        payload = gzip.compress(bytes(range(256)) * 16)
        with open(gzpath, 'wb') as ofile:
            ofile.write(payload)

        self.run_filter()

        with open(gzpath, 'rb') as ifile:
            self.assertEqual(ifile.read(), payload)

    def test_unmodified_non_utf8_file_is_left_untouched(self):
        # A file with no staging path in it should not be rewritten,
        # even if it does not decode as UTF-8.
        datpath = os.path.join(self.tooldir, 'testing', 'notes.txt')
        payload = b'resistance 4.5 \xb5m\n\xff\xfe\n'
        with open(datpath, 'wb') as ofile:
            ofile.write(payload)

        self.run_filter()

        with open(datpath, 'rb') as ifile:
            self.assertEqual(ifile.read(), payload)

    def test_staging_path_is_still_replaced(self):
        rcpath = os.path.join(self.tooldir, 'setup.lym')
        with open(rcpath, 'w') as ofile:
            ofile.write('path ' + self.stagingdir + '/libs.ref\n')

        total = self.run_filter()

        with open(rcpath, 'r') as ifile:
            self.assertEqual(ifile.read(), 'path ' + self.finaldir + '/libs.ref\n')
        self.assertEqual(total, 1)

    def test_text_file_under_directory_named_gz_is_filtered(self):
        gzdir = os.path.join(self.tooldir, 'archive.gz')
        os.makedirs(gzdir)
        rcpath = os.path.join(gzdir, 'setup.lym')
        with open(rcpath, 'w') as ofile:
            ofile.write('path ' + self.stagingdir + '\n')

        self.run_filter()

        with open(rcpath, 'r') as ifile:
            self.assertEqual(ifile.read(), 'path ' + self.finaldir + '\n')


if __name__ == '__main__':
    unittest.main()
