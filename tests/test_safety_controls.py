#!/usr/bin/env python3
"""Exercise fail-fast stability-deck safety controls."""

import pathlib
import subprocess
import sys
import tempfile


def replace_nev(deck, value):
    lines = deck.splitlines()
    marker = next(index for index, line in enumerate(lines) if "NEV NITMAX" in line)
    card = marker + 1
    if int(lines[card][:7]) != 1:
        raise ValueError("unexpected NEV card")
    lines[card] = f"{value:7d}" + lines[card][7:]
    return "\n".join(lines) + "\n"


def replace_mpinit(deck, value):
    lines = deck.splitlines()
    marker = next(index for index, line in enumerate(lines) if "NEV NITMAX" in line)
    card = marker + 1
    if int(lines[card][-7:]) != 0:
        raise ValueError("unexpected MPINIT card")
    lines[card] = lines[card][:-7] + f"{value:7d}"
    return "\n".join(lines) + "\n"


def replace_mmaxdf(deck, value):
    lines = deck.splitlines()
    marker = next(index for index, line in enumerate(lines) if "MMAXDF" in line)
    card = marker + 1
    if int(lines[card][35:42]) != 230:
        raise ValueError("unexpected MMAXDF card")
    lines[card] = lines[card][:35] + f"{value:7d}" + lines[card][42:]
    return "\n".join(lines) + "\n"


def replace_stability_range(deck, minimum, maximum):
    lines = deck.splitlines()
    marker = next(index for index, line in enumerate(lines) if "MM  NMIN  NMAX" in line)
    card = marker + 1
    if (int(lines[card][29:35]), int(lines[card][35:41])) != (-14, 14):
        raise ValueError("unexpected stability N range")
    lines[card] = lines[card][:29] + f"{minimum:6d}{maximum:6d}" + lines[card][41:]
    return "\n".join(lines) + "\n"


def extend_stability_range(deck, minimum, maximum):
    lines = replace_stability_range(deck, minimum, maximum).splitlines()
    headers = [index for index, line in enumerate(lines) if line.startswith("C M=")]
    if len(headers) < 2:
        raise ValueError("stability table header not found")
    first = headers[1] + 1
    last = first
    rows = {}
    while last < len(lines) and not lines[last].startswith("C"):
        line = lines[last]
        if len(line) < 120:
            raise ValueError("malformed stability table row")
        toroidal = int(line[117:120])
        rows[toroidal] = [int(line[5 + 2 * mode : 7 + 2 * mode]) for mode in range(56)]
        last += 1

    replacement = []
    for toroidal in range(minimum, maximum + 1):
        flags = rows.get(toroidal, [0] * 56)
        replacement.append(
            " " * 5 + "".join(f"{flag:2d}" for flag in flags) + f"{toroidal:3d}"
        )
    lines[first:last] = replacement
    return "\n".join(lines) + "\n"


def keep_one_highest_stability_mode(deck, poloidal, toroidal):
    lines = deck.splitlines()
    headers = [index for index, line in enumerate(lines) if line.startswith("C M=")]
    if len(headers) < 2:
        raise ValueError("stability table header not found")
    index = headers[1] + 1
    retained = 0
    while index < len(lines) and not lines[index].startswith("C"):
        line = lines[index]
        row_n = int(line[117:120])
        flags = [int(line[5 + 2 * mode : 7 + 2 * mode]) for mode in range(56)]
        if flags[poloidal] != 0:
            flags[poloidal] = int(row_n == toroidal)
            retained += flags[poloidal]
        lines[index] = " " * 5 + "".join(f"{flag:2d}" for flag in flags)
        lines[index] += f"{row_n:3d}"
        index += 1
    if retained != 1:
        raise ValueError("requested highest stability mode is not unique")
    return "\n".join(lines) + "\n"


def limit_equilibrium_modes(deck, maximum):
    lines = deck.splitlines()
    settings = (
        next(index for index, line in enumerate(lines) if "MM  NMIN  NMAX" in line) + 1
    )
    if int(lines[settings][5:11]) != 14:
        raise ValueError("unexpected MM card")
    lines[settings] = lines[settings][:5] + f"{maximum:6d}" + lines[settings][11:]
    header = next(
        index
        for index, line in enumerate(lines)
        if line.startswith("C M=") and "0 1 2 3 4 5 6" in line
    )
    index = header + 1
    while not lines[index].startswith("C"):
        line = lines[index]
        flags = [int(line[5 + 2 * mode : 7 + 2 * mode]) for mode in range(37)]
        toroidal = int(line[79:82])
        flags[maximum + 1 :] = [0] * (36 - maximum)
        lines[index] = " " * 5 + "".join(f"{flag:2d}" for flag in flags)
        lines[index] += f"{toroidal:3d}"
        index += 1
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
            timeout=50,
        )
        return result


def main():
    binary = str(pathlib.Path(sys.argv[1]).resolve())
    repo = pathlib.Path(__file__).resolve().parents[1]
    fixture = repo / "QAS3_fx_benchmark"
    deck = (fixture / "QAS3_fx_cur_bench_n1.data").read_text()
    equilibrium = (fixture / "fort.18").read_text()

    nev_deck = replace_nev(deck, 2)
    nev_deck = replace_mmaxdf(nev_deck, 24)
    nev_deck = limit_equilibrium_modes(nev_deck, 4)
    nev = run(binary, nev_deck, equilibrium)
    assert nev.returncode != 0
    assert "LMNV 94 LMNL 94 LMNB 95" in nev.stdout
    assert "Number of Modes in the Lambda Reconstruction Table: 522" in nev.stdout
    assert "NEV=     2 is unsupported" in nev.stdout
    assert "separate AL0 shifts" in nev.stdout
    assert "outside of expected range" not in nev.stdout

    extended_deck = replace_nev(extend_stability_range(deck, -28, 42), 2)
    extended = run(binary, extended_deck, equilibrium)
    assert extended.returncode != 0
    assert "LMNV 94 LMNL304 LMNB305" in extended.stdout
    assert "Number of Modes in the Lambda Reconstruction Table:1752" in extended.stdout
    assert "NEV=     2 is unsupported" in extended.stdout
    assert "N ranges exceed" not in extended.stdout
    assert "outside of expected range" not in extended.stdout

    reversed_range = run(binary, replace_stability_range(deck, 5, -5), equilibrium)
    assert reversed_range.returncode != 0
    assert "TERPSICHORE INPUT ERROR: invalid N ranges:" in reversed_range.stdout
    assert "-10     10      5     -5" in reversed_range.stdout
    assert "outside of expected range" not in reversed_range.stdout

    nonperiodic_sum_deck = replace_mmaxdf(deck, 19)
    nonperiodic_sum_deck = limit_equilibrium_modes(nonperiodic_sum_deck, 4)
    nonperiodic_sum_deck = keep_one_highest_stability_mode(
        nonperiodic_sum_deck, 10, -8
    )
    nonperiodic_sum = run(binary, nonperiodic_sum_deck, equilibrium)
    assert nonperiodic_sum.returncode != 0
    assert "mxdif=    20  or nxdifr=    -5  out of range" in nonperiodic_sum.stdout
    assert "outside of expected range" not in nonperiodic_sum.stdout

    lambda_bounds = run(binary, replace_mmaxdf(deck, 24), equilibrium)
    assert lambda_bounds.returncode != 0
    assert "lambda mxdif=    25 or nxdif=   -20 out of range" in lambda_bounds.stdout
    assert "outside of expected range" not in lambda_bounds.stdout

    bounds = run(binary, replace_mpinit(deck, 1000), equilibrium)
    assert bounds.returncode != 0
    assert "mxdif=  2002  or nxdifr=    -9  out of range" in bounds.stdout
    assert "outside of expected range" not in bounds.stdout
    print("TERPSICHORE stability safety controls: PASS")


if __name__ == "__main__":
    main()
