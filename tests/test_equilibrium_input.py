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


def remove_one_equilibrium_mode(deck):
    lines = deck.splitlines()
    grid_marker = next(
        index for index, line in enumerate(lines) if "NJ    NK  IVAC  LSSL" in line
    )
    table_marker = next(
        index
        for index, line in enumerate(lines)
        if "TABLE OF FOURIER COEFFIENTS FOR BOOZER" in line
    )
    table_header = next(
        index for index in range(table_marker, len(lines)) if lines[index].startswith("C M=")
    )
    controls_marker = next(
        index for index in range(table_header, len(lines)) if "LLAMPR" in lines[index]
    )
    table_rows = list(range(table_header + 1, controls_marker - 1))
    active = set()
    parsed = {}
    for row in table_rows:
        if len(lines[row]) < 80:
            raise ValueError("unexpected equilibrium mode-table width")
        flags = [int(lines[row][5 + 2 * m : 7 + 2 * m]) for m in range(37)]
        toroidal = int(lines[row][79:])
        parsed[row] = (flags, toroidal)
        active.update((m, toroidal) for m, flag in enumerate(flags) if flag)

    removed = max(active - {(0, 0)}, key=lambda mode: (mode[0], abs(mode[1]), mode[1]))
    for row, (flags, toroidal) in parsed.items():
        if toroidal == removed[1]:
            flags[removed[0]] = 0
            lines[row] = " " * 5 + "".join(f"{flag:2d}" for flag in flags) + f"{toroidal:3d}"
            break
    active.remove(removed)

    nonzero = active - {(0, 0)}
    trigonometric = set()
    for left in nonzero:
        for right in nonzero:
            trigonometric.add((left[0] - right[0], left[1] - right[1]))
            trigonometric.add((left[0] + right[0], left[1] + right[1]))
    grid = [int(value) for value in lines[grid_marker + 1].split()]
    grid[3] = len(trigonometric)
    lines[grid_marker + 1] = (
        " " * 5
        + "".join(f"{value:6d}" for value in grid[:5])
        + f"{grid[5]:7d}{grid[6]:7d}"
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


def assert_equilibrium_mode_subset(binary, deck, equilibrium):
    result, _ = run(binary, remove_one_equilibrium_mode(deck), equilibrium)
    assert result.returncode == 0, result.stdout[-2000:]
    match = re.search(r"EIGENVALUE FROM NORMALIZATION =\s*([-+0-9.E]+)", result.stdout)
    assert match is not None
    assert math.isfinite(float(match.group(1)))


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
    assert_equilibrium_mode_subset(binary, deck, equilibrium)
    assert_invalid_flag(binary, deck, equilibrium)
    print("TERPSICHORE equilibrium input: PASS")


if __name__ == "__main__":
    main()
