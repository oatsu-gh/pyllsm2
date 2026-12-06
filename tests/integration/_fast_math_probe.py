"""Analysis + synthesis of a fixed signal; run as a script to save the result (npz)."""

from __future__ import annotations

import sys

import numpy as np

import pyllsm2 as m


def _signal(fs: int, seconds: float) -> tuple[np.ndarray, np.ndarray, float]:
    """Harmonic signal with vibrato plus noise, and its F0 (5 ms frames)."""
    thop = 0.005
    t = np.arange(int(fs * seconds)) / fs
    f0_t = 220 * (1 + 0.03 * np.sin(2 * np.pi * 5.5 * t))
    phase = 2 * np.pi * np.cumsum(f0_t) / fs
    x = sum(np.sin(k * phase) / k for k in range(1, 40) if k * 220 * 1.03 < fs / 2)
    rng = np.random.default_rng(0)
    x = 0.1 * x + 0.003 * rng.standard_normal(t.size)
    nfrm = int(seconds / thop)
    f0 = 220 * (1 + 0.03 * np.sin(2 * np.pi * 5.5 * np.arange(nfrm) * thop))
    return x.astype(np.float32), f0.astype(np.float32), thop


def run() -> dict[str, np.ndarray]:
    """Analyze, convert to layer 1 and synthesize (harmonic part, layer-0 and layer-1 paths)."""
    fs = 24000
    x, f0, thop = _signal(fs, 2.0)
    opt = m.AnalysisOptions()
    opt.thop = thop
    l0 = m.analyze(opt, x, float(fs), f0)
    out = {'module': np.array(sys.modules['pyllsm2._pyllsm2_cffi'].__file__)}
    out['f0'] = np.array(l0.f0)
    out['y_sin'] = np.array(m.synthesize(m.SynthesisOptions(fs), l0).y_sin)
    l1 = l0.to_layer1(1024)
    out['rd'] = np.array(l1.rd)
    out['vtmagn'] = np.array(l1.vtmagn)
    out['y_resynth'] = np.array(m.synthesize(m.SynthesisOptions(fs), l1.to_layer0()).y_sin)
    out['y_l1'] = np.array(m.synthesize(m.SynthesisOptions(fs), l1).y_sin)
    return out


if __name__ == '__main__':
    np.savez(sys.argv[1], allow_pickle=False, **run())
