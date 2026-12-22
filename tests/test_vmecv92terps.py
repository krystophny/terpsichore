#!/usr/bin/env python3
"""Exercise the standalone VMEC text-to-TERPSICHORE converter."""

import math
import pathlib
import subprocess
import sys
import tempfile


def synthetic_vmec(*, iasym=0, duplicate_fine_mode=False, truncated=False):
    fine_mode = "0 0" if duplicate_fine_mode else "1 5"
    records = [
        "VMEC VERSION = 9.0",
        "1.25 0.5 0.0 1 2.0 3.0 4.0",
        f"5 2 2 1 1 2 0 0 {iasym} 0 0",
        "0 0 0 0 0 100",
        "NONE",
        "'JS: ' 1",
        "0 0",
        "2.0 -0.0 0.0",
        "0 0",
        "10.0 20.0 0.0 0.0 0.0 0.0 0.0",
        fine_mode,
        "11.0 21.0 0.0 0.0 0.0 0.0 0.0",
        "'JS: ' 2",
        "3.0 -0.1 0.2",
        "30.0 40.0 0.0 0.0 0.0 0.0 0.0",
        "31.0 41.0 0.0 0.0 0.0 0.0 0.0",
        " ".join(str(value) for value in range(12)),
        "0.5 7.0 11.0 0.0 13.0 0.0 0.0 17.0 0.0 0.0",
    ]
    if truncated:
        records.pop()
    return "\n".join(records) + "\n"


def run(binary, input_text, *arguments):
    with tempfile.TemporaryDirectory() as temporary:
        work = pathlib.Path(temporary)
        input_path = work / "wout.txt"
        terps_path = work / "fort.18"
        baspl_path = work / "fort.73"
        input_path.write_text(input_text)
        command = [binary, str(input_path), str(terps_path), str(baspl_path)]
        command.extend(arguments)
        result = subprocess.run(
            command,
            cwd=work,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=20,
        )
        terps = terps_path.read_text() if terps_path.exists() else ""
        baspl = baspl_path.read_text() if baspl_path.exists() else ""
        return result, terps, baspl


def assert_synthetic_mapping(binary):
    result, terps, baspl = run(binary, synthetic_vmec())
    assert result.returncode == 0, result.stdout
    terps_lines = terps.splitlines()
    baspl_lines = baspl.splitlines()
    assert baspl_lines[0].split() == ["5", "2", "2"]

    geometry = [[float(value) for value in line.split()] for line in terps_lines[1:9]]
    assert geometry[0] == [0.0, 0.0, 2.0, 0.0, 20.0]
    assert geometry[2] == [1.0, 5.0, 0.0, 0.0, 21.0]
    assert geometry[4] == [0.0, 0.0, 3.0, -0.1, 40.0]
    assert geometry[6] == [1.0, 5.0, 0.0, 0.0, 41.0]
    baspl_geometry = [float(value) for value in baspl_lines[5].split()]
    assert baspl_geometry == [0.0, 0.0, 3.0, -0.1, 30.0]

    radial = [float(value) for line in terps_lines[9:] for value in line.split()]
    expected = [0.0] * 5 + [0.5, 7.0, 11.0 * 16.0 * math.atan(1.0) * 1e-7, -13.0, 17.0]
    assert len(radial) == len(expected)
    for actual, reference in zip(radial, expected):
        assert math.isclose(actual, reference, rel_tol=2e-14, abs_tol=2e-14)


def assert_qas3_reference(binary):
    repo = pathlib.Path(__file__).resolve().parents[1]
    benchmark = repo / "QAS3_fx_benchmark"
    input_text = (benchmark / "wout_QAS3_fx_cur75_bench.txt").read_text()
    reference = (benchmark / "fort.18").read_text()
    result, terps, _ = run(binary, input_text)
    assert result.returncode == 0, result.stdout

    generated_lines = terps.splitlines()
    reference_lines = reference.splitlines()
    assert generated_lines[0].split() == reference_lines[0].split()
    generated = [float(value) for line in generated_lines[1:] for value in line.split()]
    expected = [float(value) for line in reference_lines[1:] for value in line.split()]
    assert len(generated) == len(expected)
    assert generated[2] != 0.0
    for index, (actual, wanted) in enumerate(zip(generated, expected)):
        assert math.isclose(actual, wanted, rel_tol=3e-13, abs_tol=3e-13), (
            index,
            actual,
            wanted,
        )


def assert_failure(binary, input_text, expected_message):
    result, terps, baspl = run(binary, input_text)
    assert result.returncode != 0
    assert expected_message in result.stdout, result.stdout
    assert not terps
    assert not baspl


def assert_same_path_is_safe(binary):
    with tempfile.TemporaryDirectory() as temporary:
        path = pathlib.Path(temporary) / "wout.txt"
        original = synthetic_vmec()
        path.write_text(original)
        result = subprocess.run(
            [binary, str(path), str(path)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=20,
        )
        assert result.returncode != 0
        assert "input and TERPSICHORE output paths must differ" in result.stdout
        assert path.read_text() == original


def main():
    binary = str(pathlib.Path(sys.argv[1]).resolve())
    assert_synthetic_mapping(binary)
    assert_qas3_reference(binary)
    assert_failure(binary, synthetic_vmec(iasym=1), "asymmetric VMEC equilibria")
    assert_failure(binary, synthetic_vmec(truncated=True), "half-mesh radial arrays")
    assert_failure(binary, synthetic_vmec(duplicate_fine_mode=True), "duplicate mode")
    assert_same_path_is_safe(binary)
    print("vmecv92terps input and mapping: PASS")


if __name__ == "__main__":
    main()
