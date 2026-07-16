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

    nev = run(binary, replace_nev(deck, 2), equilibrium)
    assert nev.returncode != 0
    assert "NEV=     2 is unsupported" in nev.stdout
    assert "separate AL0 shifts" in nev.stdout

    bounds = run(binary, replace_mpinit(deck, 1000), equilibrium)
    assert bounds.returncode != 0
    assert "mxdif=  2002  or nxdifr=    -9  out of range" in bounds.stdout
    assert "outside of expected range" not in bounds.stdout
    print("TERPSICHORE stability safety controls: PASS")


if __name__ == "__main__":
    main()
