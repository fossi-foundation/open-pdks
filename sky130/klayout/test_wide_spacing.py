"""Run with python3 sky130/klayout/test_wide_spacing.py. Requires the KLayout CLI and klayout.db."""

import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from klayout import db

DECK = Path(__file__).resolve().with_name("sky130.lydrc")
# GDS layer, wide spacing rule, minimum gap in nm.
METALS = [(68, "m1.3ab", 280), (69, "m2.3ab", 280), (70, "m3.3ab", 400), (71, "m4.5ab", 400)]


def check(name, shapes, expect, hierarchical=False):
    layout = db.Layout()
    layout.dbu = 0.001
    top = layout.create_cell("TOP")
    pad = layout.create_cell("PAD") if hierarchical else top
    if hierarchical:
        top.insert(db.CellInstArray(pad.cell_index(), db.Trans()))

    for layer, _, limit in METALS:
        index = layout.layer(layer, 20)
        pad.shapes(index).insert(db.Box(0, 0, 4000, 4000))
        for box in shapes(limit):
            top.shapes(index).insert(db.Box(*box))

    with tempfile.TemporaryDirectory() as tmp:
        gds = Path(tmp) / "input.gds"
        report = Path(tmp) / "report.lyrdb"
        layout.write(str(gds))
        cmd = [
            "klayout",
            "-b",
            "-r",
            str(DECK),
            "-rd",
            "input=" + str(gds),
            "-rd",
            "report=" + str(report),
        ]
        run = subprocess.run(
            cmd,
            cwd=tmp,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=120,
            check=False,
        )
        if run.returncode or not report.exists():
            raise RuntimeError(run.stdout)
        categories = {
            item.findtext("category").strip("'")
            for item in ET.parse(report).findall("./items/item")
        }

    rules = {rule for _, rule, _ in METALS}
    actual = categories & rules
    expected = rules if expect else set()
    if actual != expected:
        raise AssertionError(f"{name} expected {sorted(expected)}, got {sorted(actual)}")
    print(f"PASS {name}")


def branches(gap):
    return [(4000, 1200, 6400, 1800), (4000, 1800 + gap, 6400, 3100)]


def test_wide_spacing():
    check("continuous metal", lambda d: [(4000, 1700, 7000, 2300)], False)
    check("join across cells", lambda d: [(4000, 1700, 7000, 2300)], False, hierarchical=True)
    check("corner contact", lambda d: [(4000, 4000, 7000, 4600)], True)
    check("wide to narrow", lambda d: [(4000 + d - 5, 1700, 7000, 2300)], True)
    check("wide to wide", lambda d: [(4000 + d - 5, 0, 9000, 4000)], True)
    check("exact limit", lambda d: [(4000 + d, 1700, 7000, 2300)], False)
    # A real notch still counts when both sides belong to one polygon.
    check("notch", lambda d: [(4000, 0, 5500, 600), (4000 + d - 5, 0, 5500, 3000)], True)
    check("attached branches below limit", lambda d: branches(d - 5), True)
    check("attached branches at limit", branches, False)
    # A gap alongside the end of a short extension also falls within reach.
    check(
        "short extension",
        lambda d: [(4000, 1200, 4200, 1800), (4200 + d - 5, 1200, 6600, 1800)],
        True,
    )
    # The same sub-limit spacing is legal beyond the reach of the wide rule.
    check(
        "remote gap", lambda d: [(4000, 1200, 7000, 1800), (5000, 1800 + d - 5, 7000, 3100)], False
    )


if __name__ == "__main__":
    test_wide_spacing()
