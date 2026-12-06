"""Tests: vendored source fixes (vendor/PATCHES.md) and fast-math safety."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

import pyllsm2 as m

ffi = m.raw.ffi
lib = m.raw.lib


def _fp(a: np.ndarray) -> object:
    return ffi.cast('float*', a.ctypes.data)


def _take(ptr: object, n: int) -> np.ndarray:
    return m.raw.copy_fp_ptr(ptr, n)


def _noise_chunk(fs: int, seconds: float) -> m.Layer0Features:
    """Analyze stationary white noise (all frames unvoiced)."""
    rng = np.random.default_rng(0)
    x = (0.1 * rng.standard_normal(int(fs * seconds))).astype(np.float32)
    opt = m.AnalysisOptions()
    opt.thop = 0.005
    nfrm = int(seconds / opt.thop)
    return m.analyze(opt, x, float(fs), np.zeros(nfrm, np.float32))


def test_lfmodel_spectrum_nan_guard_survives() -> None:
    """NaN at very high frequencies is replaced by 0 (isnan is not optimized away)."""
    model = lib.cig_lfmodel_from_rd(1.0, 0.01, 1.0)
    freq = np.logspace(1, 9.3, 200).astype(np.float32)
    phase = np.zeros_like(freq)
    magn = _take(lib.cig_lfmodel_spectrum(model, _fp(freq), freq.size, _fp(phase)), freq.size)
    assert np.isfinite(magn).all() and np.isfinite(phase).all()
    assert (magn[freq > 1e9] == 0).all()
    assert (magn[freq < 1e8] > 0).all()


def test_to_layer1_with_unvoiced_frames_is_finite() -> None:
    """Rd = 0 (unvoiced) frames go through interp_in_blank and stay finite."""
    fs, nhop = 16000, 80
    f0 = np.array([0, 0, 200, 210, 0, 0, 220, 230, 0], np.float32)
    nhar = np.where(f0 > 0, 30, 0).astype(np.int32)
    ampl = np.zeros((f0.size, 30), np.float32)
    ampl[f0 > 0] = 1.0 / np.arange(1, 31, dtype=np.float32)
    phse = np.zeros_like(ampl)
    opt = m.AnalysisOptions()
    opt.thop = nhop / fs
    l0 = m.Layer0Features.from_arrays(f0, ampl, phse, nhar=nhar, fs=fs, options=opt)
    l1 = l0.to_layer1(512)
    assert np.isfinite(l1.rd).all()
    assert (l1.rd > 0).all()
    assert np.isfinite(l1.vtmagn[f0 > 0]).all()


@pytest.mark.parametrize('nhar', [1, 2])
def test_harmonic_envelope_few_harmonics(nhar: int) -> None:
    """cig_spec2env with nhar <= 2 is finite and reproducible (ciglet #4)."""
    nfft = 1024
    ampl = np.linspace(1.0, 0.5, nhar).astype(np.float32)
    outs = []
    for _ in range(3):
        _ = [np.empty(4096, np.float32) for _ in range(8)]  # heap churn
        outs.append(
            _take(lib.llsm_harmonic_envelope(_fp(ampl), nhar, 0.0125, nfft), nfft // 2 + 1)
        )
    assert np.isfinite(outs[0]).all()
    for y in outs[1:]:
        np.testing.assert_array_equal(y, outs[0])


def _rss_bytes() -> int:
    return int(Path('/proc/self/statm').read_text().split()[1]) * 4096


@pytest.mark.skipif(not sys.platform.startswith('linux'), reason='uses /proc/self/statm')
def test_coder_decode_layer0_does_not_leak() -> None:
    """Repeated layer-0 decoding keeps RSS flat (libllsm2 #12)."""
    fs = 16000
    t = np.arange(fs) / fs
    x = sum(np.sin(2 * np.pi * 200 * k * t) / k for k in range(1, 30)).astype(np.float32)
    opt = m.AnalysisOptions()
    opt.thop = 0.005
    opt.maxnhar = 200
    l0 = m.analyze(opt, 0.1 * x, float(fs), np.full(200, 200, np.float32))
    l1 = l0.to_layer1(1024)
    with m.Coder(l1, 64, 5) as coder:
        enc = lib.llsm_coder_encode(coder.ptr, l1.ptr.frames[100])

        def run(n: int) -> None:
            for _ in range(n):
                lib.llsm_delete_container(lib.llsm_coder_decode_layer0(coder.ptr, enc))

        try:
            run(2000)
            before = _rss_bytes()
            run(20000)
            growth = _rss_bytes() - before
        finally:
            m.raw.free(enc)
    # The leak was nhar * 4 bytes per call (~20000 * 160 B = 3 MB here).
    assert growth < 1_000_000


def test_phasepropagate_long_chunk_is_accurate() -> None:
    """Propagated phase stays exact on long chunks (double accumulation + wrap)."""
    nfrm, k, thop = 100_000, 20, 0.005
    f0 = np.full(nfrm, 220.37, np.float32)
    nhar = np.full(nfrm, k, np.int32)
    ampl = np.ones((nfrm, k), np.float32)
    opt = m.AnalysisOptions()
    opt.thop = thop
    l0 = m.Layer0Features.from_arrays(
        f0, ampl, np.zeros_like(ampl), nhar=nhar, fs=16000, options=opt
    )
    l0.phasepropagate(1)
    phse = np.array(l0.phse, np.float64)
    assert np.isfinite(phse).all()
    theta = np.cumsum(f0.astype(np.float64)) * float(np.float32(thop)) * 2 * np.pi
    expected = theta[:, None] * np.arange(1, k + 1)
    err = np.angle(np.exp(1j * (phse - expected)))
    assert np.abs(err).max() < 1e-3


def test_noise_has_no_template_loop() -> None:
    """Synthesized noise has no autocorrelation peak at the old 20000-sample loop."""
    fs = 48000
    chunk = _noise_chunk(fs, 2.0)
    y = np.asarray(m.synthesize(m.SynthesisOptions(fs), chunk).y_noise, np.float64)
    y = y[fs // 10 : -fs // 10]
    n = y.size
    spec = np.fft.rfft(y, 2 * n)
    ac = np.fft.irfft(spec * np.conj(spec))[:n]
    ac /= ac[0]
    assert np.abs(ac[19700:20200]).max() < 0.1


def test_fast_math_keeps_subnormals() -> None:
    """Loading the extension does not enable FTZ/DAZ for the process (no crtfastmath)."""
    tiny = np.array([1e-38], np.float32) * np.float32(1e-3)
    assert tiny[0] > 0
    assert np.float64(1e-308) * 1e-5 > 0


@pytest.mark.parametrize(('fs', 'nhop'), [(24000, 120), (22050, 56), (48000, 52)])
def test_layer1_synthesis_frames_are_not_shifted(fs: int, nhop: int) -> None:
    """Layer-1 synthesis places frames at round(i * thop * fs), like the layer-0 path.

    float32(nhop / fs) * fs falls just below nhop for these settings, so truncation
    shifted every frame one sample early.
    """
    k = 30
    f0 = np.zeros(220, np.float32)
    f0[10:210] = 200 + 20 * np.sin(np.arange(200) / 15)
    nhar = np.where(f0 > 0, k, 0).astype(np.int32)
    ampl = np.zeros((f0.size, k), np.float32)
    ampl[f0 > 0] = 0.1 / np.arange(1, k + 1)
    opt = m.AnalysisOptions()
    opt.thop = nhop / fs
    l0 = m.Layer0Features.from_arrays(f0, ampl, np.zeros_like(ampl), nhar=nhar, fs=fs, options=opt)
    l1 = l0.to_layer1(1024)
    y1 = np.asarray(m.synthesize(m.SynthesisOptions(fs), l1).y_sin, np.float64)
    y0 = np.asarray(m.synthesize(m.SynthesisOptions(fs), l1.to_layer0()).y_sin, np.float64)
    err = {lag: np.sum((np.roll(y1, lag) - y0) ** 2) for lag in (-1, 0, 1)}
    assert err[0] < min(err[-1], err[1])
