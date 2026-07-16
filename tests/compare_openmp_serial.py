#!/usr/bin/env python3
"""Require byte-identical QAS3 physics products from serial and OpenMP builds."""

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile


PRODUCTS = (
    "fort.16",
    "fort.17",
    "fort.22",
    "fort.23",
    "fort.24",
    "tpr16_dat_pvi",
    "tpr16_dat_wall",
)


def run(binary, fixture, output):
    shutil.copyfile(fixture / "fort.18", output / "fort.18")
    deck = (fixture / "QAS3_fx_cur_bench_n1.data").read_text()
    result = subprocess.run(
        [binary],
        cwd=output,
        input=deck,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout[-2000:]
    match = re.search(r"EIGENVALUE FROM NORMALIZATION =\s*([-+0-9.E]+)", result.stdout)
    assert match is not None
    return match.group(1)


def main():
    serial = str(pathlib.Path(sys.argv[1]).resolve())
    openmp = str(pathlib.Path(sys.argv[2]).resolve())
    fixture = pathlib.Path(__file__).resolve().parents[1] / "QAS3_fx_benchmark"
    with tempfile.TemporaryDirectory() as temporary:
        root = pathlib.Path(temporary)
        serial_output = root / "serial"
        openmp_output = root / "openmp"
        serial_output.mkdir()
        openmp_output.mkdir()
        serial_value = run(serial, fixture, serial_output)
        openmp_value = run(openmp, fixture, openmp_output)
        assert serial_value == openmp_value
        for product in PRODUCTS:
            assert (serial_output / product).read_bytes() == (
                openmp_output / product
            ).read_bytes(), product
    print("TERPSICHORE serial/OpenMP byte equivalence: PASS")


if __name__ == "__main__":
    main()
