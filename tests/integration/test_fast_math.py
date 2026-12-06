"""Tests: the fast-math build matches a strict-math build (PYLLSM2_STRICT_MATH=1)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from tests.integration._fast_math_probe import run

ROOT = Path(__file__).resolve().parents[2]
PROBE = Path(__file__).with_name('_fast_math_probe.py')


def _build_strict(dst: Path) -> None:
    """Build the extension with strict math into ``dst/pyllsm2`` (cffi compiles in cwd)."""
    no_bin = shutil.ignore_patterns('*.so', '*.pyd', '__pycache__')
    shutil.copytree(ROOT / 'src', dst / 'src', ignore=no_bin)
    shutil.copytree(ROOT / 'vendor', dst / 'vendor')
    shutil.copytree(ROOT / 'src' / 'pyllsm2', dst / 'pyllsm2', ignore=no_bin)
    code = (
        "import runpy; runpy.run_path('src/pyllsm2/_build.py')['ffibuilder'].compile(tmpdir='.')"
    )
    env = {**os.environ, 'PYLLSM2_STRICT_MATH': '1'}
    r = subprocess.run(
        [sys.executable, '-c', code], cwd=dst, env=env, capture_output=True, text=True
    )
    if r.returncode != 0:
        pytest.skip(f'cannot build the strict extension: {r.stderr[-500:]}')


def _snr(ref: np.ndarray, y: np.ndarray) -> float:
    return float(10 * np.log10(np.sum(ref**2) / max(np.sum((ref - y) ** 2), 1e-30)))


def test_fast_math_matches_strict(tmp_path: Path) -> None:
    """Analysis features and layer-0 synthesis agree between strict and fast builds.

    The layer-1 synthesis path is not compared: layer0.c truncates ``i * thop * fs``
    to a sample index, so the two builds can place frames one sample apart.
    """
    _build_strict(tmp_path)
    out = tmp_path / 'strict.npz'
    env = {**os.environ, 'PYTHONPATH': str(tmp_path)}
    subprocess.run([sys.executable, str(PROBE), str(out)], env=env, check=True)
    strict = np.load(out)
    assert str(strict['module']).startswith(str(tmp_path))

    fast = run()

    np.testing.assert_allclose(fast['f0'], strict['f0'], rtol=1e-4)
    np.testing.assert_allclose(fast['rd'], strict['rd'], rtol=1e-2, atol=1e-3)
    np.testing.assert_allclose(fast['vtmagn'], strict['vtmagn'], atol=2.0)
    assert np.median(np.abs(fast['vtmagn'] - strict['vtmagn'])) < 0.01
    assert _snr(strict['y_sin'], fast['y_sin']) > 50
    assert _snr(strict['y_resynth'], fast['y_resynth']) > 50
