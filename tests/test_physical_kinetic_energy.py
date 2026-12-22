#!/usr/bin/env python3
"""The physical kinetic energy (MODELK = 2, 3) is positive in both components.

The mass matrix carries |xi_perp|^2 with xi_perp built from the radial
amplitude xi (sine series) and the tangential amplitude eta (cosine series).
Its eta-eta block BD is a Gram matrix weighted by sqrt(g) |grad s|^2 / B^2 > 0,
so in every plasma interval its diagonal is nonzero, has the sign of the
reduced kinetic energy (MODELK = 0), and satisfies the Cauchy-Schwarz bound of a
2 x 2 principal minor. The deck option LRHSPR = 9 prints the first 2 x 2 corner of the blocks.
"""

import pathlib
import re
import subprocess
import sys
import tempfile


def set_card(lines, marker, start, width, value, offset=1):
    card = next(i for i, line in enumerate(lines) if marker in line) + offset
    lines[card] = lines[card][:start] + f"{value:{width}d}" + lines[card][start + width :]


def tangential_blocks(binary, deck, equilibrium, model):
    lines = deck.splitlines()
    card = next(i for i, line in enumerate(lines) if "MODELK" in line)
    lines[card] = re.sub(r"(MODELK =\s*)\d+", rf"\g<1>{model}", lines[card])
    set_card(lines, "LLHSPR", 12, 12, 9)
    with tempfile.TemporaryDirectory() as temporary:
        work = pathlib.Path(temporary)
        (work / "fort.18").write_text(equilibrium)
        subprocess.run([binary], cwd=work, input="\n".join(lines) + "\n", text=True,
                       capture_output=True, timeout=100, check=True)
        text = (work / "fort.16").read_text(errors="replace").splitlines()
    start = next(i for i, line in enumerate(text) if "RHSMAT1" in line)
    rows = []
    for line in text[start + 1 :]:
        words = line.split()
        if len(words) == 5 and re.fullmatch(r"-?\d+", words[4]):
            rows.append([float(word) for word in words[:4]] + [int(words[4])])
        elif words:
            break
    assert len(rows) % 8 == 0 and rows, "RHSMAT print not found"
    return [rows[8 * k + 3] for k in range(len(rows) // 8)]


def main():
    binary = str(pathlib.Path(sys.argv[1]).resolve())
    fixture = pathlib.Path(__file__).resolve().parents[1] / "QAS3_fx_benchmark"
    deck = (fixture / "QAS3_fx_cur_bench_n1.data").read_text()
    equilibrium = (fixture / "fort.18").read_text()
    reduced = tangential_blocks(binary, deck, equilibrium, 0)
    for model in (2, 3):
        for (a, b, c, d, i), ref in zip(
            tangential_blocks(binary, deck, equilibrium, model), reduced
        ):
            # Roundoff of a vanishing sum is about 1e-16 of the reduced block.
            assert a / ref[0] > 1e-9 and d / ref[3] > 1e-9, (
                f"MODELK={model}, interval {i}: eta-eta mass {a}, {d} is not positive"
            )
            assert b * c < a * d, f"MODELK={model}, interval {i}: indefinite minor"


if __name__ == "__main__":
    main()
