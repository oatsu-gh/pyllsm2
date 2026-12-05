"""Tests: noise-model properties (psd, edc, eenv_ampl, eenv_phse, psdres)."""

from __future__ import annotations

import numpy as np
import pyllsm2 as m
import pytest

FS = 16000


def _analyze() -> m.Layer0Features:
    t = np.arange(int(0.3 * FS)) / FS
    rng = np.random.default_rng(0)
    x = 0.3 * np.sin(2 * np.pi * 150 * t) + 0.02 * rng.standard_normal(t.size)
    opt = m.AnalysisOptions()
    f0 = np.full(int(0.3 / opt.thop) + 1, 150.0, dtype=np.float32)
    f0[:3] = 0.0
    return m.analyze(opt, x.astype(np.float32), FS, f0)


def _fresh_layer1(nfrm: int = 40) -> m.Layer1Features:
    f0 = np.full(nfrm, 150.0, dtype=np.float32)
    vtmagn = np.full((nfrm, 257), -40.0, dtype=np.float32)
    vsphse = np.zeros((nfrm, 4), dtype=np.float32)
    return m.Layer1Features.from_arrays(f0, np.full(nfrm, 1.5), vtmagn, vsphse, fs=FS)


def test_analyzed_noise_shapes_and_round_trip() -> None:
    """Analyze -> read -> write modified -> read back equals."""
    feat = _analyze()
    nfrm = feat.nfrm
    psd, edc, ea, ep, res = feat.psd, feat.edc, feat.eenv_ampl, feat.eenv_phse, feat.psdres
    assert psd.shape == (nfrm, 256)
    assert edc.shape == (nfrm, 4)
    assert ea.shape == ep.shape == (nfrm, 4, 4)
    assert res is not None and res.shape == (nfrm, 256)
    # Unvoiced frames keep nhar=0 and read as zeros.
    assert not ea[:3].any()

    feat.psd = psd - 3.0
    feat.edc = edc * 2.0
    feat.eenv_ampl = ea * 0.5
    feat.eenv_phse = ep + 0.1 * (ea != 0)
    feat.psdres = res + 1.0
    np.testing.assert_array_equal(feat.psd, (psd - 3.0).astype(np.float32))
    np.testing.assert_array_equal(feat.edc, (edc * 2.0).astype(np.float32))
    np.testing.assert_array_equal(feat.eenv_ampl, (ea * 0.5).astype(np.float32))
    np.testing.assert_array_equal(feat.eenv_phse, (ep + 0.1 * (ea != 0)).astype(np.float32))
    np.testing.assert_array_equal(feat.psdres, (res + 1.0).astype(np.float32))

    # Getters return copies; values survive layer conversion and chunk copies.
    got = feat.psd
    got[:] = 0.0
    assert feat.psd.min() < 0.0
    layer1 = feat.to_layer1(512)
    np.testing.assert_array_equal(layer1.psd, feat.psd)
    np.testing.assert_array_equal(layer1.copy().eenv_ampl, feat.eenv_ampl)

    feat.psdres = None
    assert feat.psdres is None


def test_writing_noise_into_fresh_layer1_changes_synthesis() -> None:
    """Default psd is -120 dB (silent noise); writing a louder psd makes it audible."""
    feat = _fresh_layer1()
    assert np.all(feat.psd == -120.0)
    assert feat.psdres is None
    opt_s = m.SynthesisOptions(fs=FS)
    silent = m.synthesize(opt_s, feat).y_noise
    feat.psd = np.full_like(feat.psd, -30.0)
    feat.edc = np.full_like(feat.edc, 1.0)
    loud = m.synthesize(opt_s, feat).y_noise
    assert np.sqrt(np.mean(loud**2)) > 100 * max(np.sqrt(np.mean(silent**2)), 1e-12)

    ea = np.zeros_like(feat.eenv_ampl)
    ea[:, :, 0] = 0.5
    feat.eenv_ampl = ea
    modulated = m.synthesize(opt_s, feat).y_noise
    assert not np.allclose(modulated, loud)


def test_noise_shape_validation() -> None:
    """Wrong shapes raise clear ValueErrors."""
    feat = _fresh_layer1(8)
    with pytest.raises(ValueError, match='psd shape mismatch'):
        feat.psd = np.zeros((8, 255))
    with pytest.raises(ValueError, match='edc shape mismatch'):
        feat.edc = np.zeros((7, 4))
    with pytest.raises(ValueError, match='eenv_ampl shape mismatch'):
        feat.eenv_ampl = np.zeros((8, 4))
    with pytest.raises(ValueError, match='eenv_phse shape mismatch'):
        feat.eenv_phse = np.zeros((8, 3, 4))
    with pytest.raises(ValueError, match='psdres shape mismatch'):
        feat.psdres = np.zeros((8, 256, 1))


def test_noise_repeated_read_write_is_stable() -> None:
    """Repeated reads/writes, removals and copies neither crash nor drift."""
    feat = _analyze()
    psd, ea, res = feat.psd, feat.eenv_ampl, feat.psdres
    assert res is not None
    for i in range(200):
        feat.psd = feat.psd
        feat.eenv_ampl = feat.eenv_ampl
        feat.eenv_phse = feat.eenv_phse
        feat.edc = feat.edc
        feat.psdres = None if i % 2 else res
        copied = feat.copy()
        copied.psd = copied.psd + 1.0
        copied.close()
    np.testing.assert_array_equal(feat.psd, psd)
    np.testing.assert_array_equal(feat.eenv_ampl, ea)
    assert feat.psdres is None
