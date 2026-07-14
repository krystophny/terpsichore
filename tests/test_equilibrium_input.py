#!/usr/bin/env python3
"""Exercise legacy and lambda-extended TERPSICHORE equilibria."""

import math
import pathlib
import re
import subprocess
import sys
import tempfile


LAMBDA_VALUE = 1.25e-6


def enable_lambda_printing(deck):
    lines = deck.splitlines()
    marker = next(index for index, line in enumerate(lines) if "LLAMPR" in line)
    values = marker + 1
    if int(lines[values][:12]) != 0:
        raise ValueError("unexpected LLAMPR value")
    lines[values] = f"{1:12d}" + lines[values][12:]
    return "\n".join(lines) + "\n"


def extend_equilibrium(equilibrium):
    lines = equilibrium.splitlines()
    header = lines[0]
    fields = header.split()
    mode_count, surface_count = int(fields[4]), int(fields[5])
    if not header.endswith("00"):
        raise ValueError("unexpected IFSQ/KPRES flags")
    lines[0] = header[:-2] + "10"
    for record in range(mode_count * surface_count):
        index = 1 + 2 * record
        values = [float(value) for value in lines[index].split()]
        if len(values) != 5:
            raise ValueError("unexpected equilibrium coefficient record")
        mode = (round(values[0]), round(values[1]))
        lambda_value = LAMBDA_VALUE if mode == (8, 0) else 0.0
        lines[index] = " " + "".join(
            f"{value:22.14E}" for value in (*values, lambda_value)
        )
    return "\n".join(lines) + "\n"


def run(binary, deck, equilibrium):
    with tempfile.TemporaryDirectory() as temporary:
        work = pathlib.Path(temporary)
        (work / "fort.18").write_text(equilibrium)
        result = subprocess.run(
            [binary],
            cwd=work,
            input=deck,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=110,
        )
        fort16 = (work / "fort.16").read_text() if (work / "fort.16").exists() else ""
        return result, fort16


def assert_legacy_result(result):
    assert result.returncode == 0, result.stdout[-2000:]
    match = re.search(r"EIGENVALUE FROM NORMALIZATION =\s*([-+0-9.E]+)", result.stdout)
    assert match is not None
    assert math.isclose(float(match.group(1)), -4.87062e-5, abs_tol=5e-11)


def assert_lambda_mapping(result, fort16):
    assert result.returncode == 0, result.stdout[-2000:]
    values = []
    indices = []
    for line in fort16.splitlines():
        if line.startswith(" FVL"):
            index = int(line[7:10])
            poloidal = int(line[10:13])
            toroidal = int(line[13:16])
            if poloidal == 8 and toroidal == 0:
                indices.append(index)
                values.append(float(line[28:40]))
    assert values
    assert min(indices) > 94
    assert all(math.isclose(value, LAMBDA_VALUE, abs_tol=5e-11) for value in values)


def assert_invalid_flag(binary, deck, equilibrium):
    lines = equilibrium.splitlines()
    if not lines[0].endswith("00"):
        raise ValueError("unexpected IFSQ/KPRES flags")
    lines[0] = lines[0][:-2] + "20"
    result, _ = run(binary, deck, "\n".join(lines) + "\n")
    assert result.returncode != 0
    assert "TERPSICHORE INPUT ERROR: IFSQ must be 0 or 1" in result.stdout


def main():
    binary = pathlib.Path(sys.argv[1]).resolve()
    repo = pathlib.Path(__file__).resolve().parents[1]
    fixture = repo / "QAS3_fx_benchmark"
    deck = (fixture / "QAS3_fx_cur_bench_n1.data").read_text()
    equilibrium = (fixture / "fort.18").read_text()
    legacy, _ = run(binary, deck, equilibrium)
    extended, fort16 = run(
        binary, enable_lambda_printing(deck), extend_equilibrium(equilibrium)
    )
    assert_legacy_result(legacy)
    assert_lambda_mapping(extended, fort16)
    assert_invalid_flag(binary, deck, equilibrium)
    print("TERPSICHORE equilibrium input: PASS")


if __name__ == "__main__":
    main()
