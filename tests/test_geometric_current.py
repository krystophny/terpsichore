#!/usr/bin/env python3
"""Require geometric sigma-Bs to use its retained Boozer expansion."""

from __future__ import annotations

import pathlib
import struct
import subprocess
import sys
import tempfile

import numpy as np


def geometric_deck(deck: str) -> str:
    lines = deck.splitlines()
    marker = next(index for index, line in enumerate(lines) if "LCURRF" in line)
    card = marker + 1
    values = lines[card].split()
    if values != ["1", "1", "2", "1"]:
        raise ValueError("unexpected current-control card")
    lines[card] = f"{9:12d}{1:12d}{2:12d}{1:12d}"
    return "\n".join(lines) + "\n"


def records(path: pathlib.Path) -> list[memoryview]:
    data = path.read_bytes()
    result = []
    position = 0
    while position < len(data):
        size = struct.unpack_from("<i", data, position)[0]
        position += 4
        result.append(memoryview(data)[position : position + size])
        position += size
        if struct.unpack_from("<i", data, position)[0] != size:
            raise ValueError("FORT.23 record markers disagree")
        position += 4
    if len(result) != 7:
        raise ValueError("FORT.23 does not contain seven records")
    return result


def sigma_bs_and_modes(path: pathlib.Path):
    value = records(path)
    ni, nj, nk, _nsta, nper, _lmns = np.frombuffer(value[0], dtype="<i4")
    points = int(nj * nk)
    surface = np.frombuffer(value[4], dtype="<f8")
    plasma_size = points * (ni + 1)
    remainder = surface.size - plasma_size
    if remainder < 4 * plasma_size or remainder % (4 * points) != 0:
        raise ValueError("FORT.23 surface record has the wrong size")
    full_size = remainder // 4
    sigma_bs = surface[full_size : full_size + plasma_size].reshape(
        (points, ni + 1), order="F"
    )

    mode_record = value[5]
    lmnb = struct.unpack_from("<i", mode_record, 0)[0]
    if not 1 <= lmnb <= 10000:
        raise ValueError("FORT.23 equilibrium mode count is invalid")
    mode_m = np.frombuffer(mode_record, dtype="<i4", count=lmnb, offset=4)
    mode_n = np.frombuffer(
        mode_record, dtype="<i4", count=lmnb, offset=4 * (lmnb + 1)
    )
    return sigma_bs, mode_m, mode_n, int(nj), int(nk), int(nper)


def retained_projection_error(path: pathlib.Path) -> float:
    sigma_bs, mode_m, mode_n, nj, nk, nper = sigma_bs_and_modes(path)
    point = np.arange(nj * nk)
    theta = 2.0 * np.pi * (point % nj) / nj
    zeta = 2.0 * np.pi * (point // nj) / (nk * nper)
    phase = np.multiply.outer(theta, mode_m) - np.multiply.outer(zeta, mode_n)
    basis = np.sin(phase)
    coefficients = 2.0 * basis.T @ sigma_bs / (nj * nk)
    zero = (mode_m == 0) & (mode_n == 0)
    coefficients[zero, :] = 0.0
    reconstructed = basis @ coefficients
    scale = max(float(np.max(np.abs(sigma_bs))), np.finfo(float).tiny)
    return float(np.max(np.abs(reconstructed - sigma_bs)) / scale)


def main() -> None:
    binary = pathlib.Path(sys.argv[1]).resolve()
    repository = pathlib.Path(__file__).resolve().parents[1]
    fixture = repository / "QAS3_fx_benchmark"
    deck = geometric_deck((fixture / "QAS3_fx_cur_bench_n1.data").read_text())
    with tempfile.TemporaryDirectory() as directory:
        work = pathlib.Path(directory)
        (work / "fort.18").write_bytes((fixture / "fort.18").read_bytes())
        result = subprocess.run(
            [binary],
            cwd=work,
            input=deck,
            text=True,
            capture_output=True,
            timeout=110,
        )
        if result.returncode != 0:
            raise RuntimeError(f"geometric-current run failed:\n{result.stdout}\n{result.stderr}")
        error = retained_projection_error(work / "fort.23")
        if error >= 5.0e-13:
            raise AssertionError(
                f"geometric sigma-Bs is not its retained expansion: {error:.3e}"
            )
    print("TERPSICHORE geometric-current reconstruction: PASS")


if __name__ == "__main__":
    main()
