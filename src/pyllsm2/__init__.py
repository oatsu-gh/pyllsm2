"""Python-first interface for the :mod:`pyllsm2` package.

The top-level package intentionally exposes only the high-level, NumPy-friendly
API. Raw CFFI bindings and native constants live under :mod:`pyllsm2.raw`.

Typical usage:

    >>> import pyllsm2
    >>> options = pyllsm2.AnalysisOptions()
    >>> layer0 = pyllsm2.analyze(options, x, fs, f0)
    >>> layer1 = pyllsm2.to_layer1(layer0, 1024)
    >>> output = pyllsm2.synthesize(pyllsm2.SynthesisOptions(fs), layer1)

For low-level access:

    >>> import pyllsm2
    >>> pyllsm2.raw.lib.llsm_create_aoptions()
"""

from . import raw
from ._wrapper import (
    FP_DTYPE,
    AnalysisOptions,
    Chunk,
    Coder,
    Layer0Features,
    Layer1Features,
    Output,
    RTSynthBuffer,
    SynthesisOptions,
    analyze,
    analyze_chunk,
    harmonic_analysis,
    ifdetector_estimate,
    lfmodel_from_rd,
    lfmodel_period,
    lfmodel_spectrum,
    qifft,
    spec2env,
    spectral_mean,
    spectrum_from_envelope,
    synthesize,
    synthesize_harmonic_frame,
    synthesize_output,
    to_layer0,
    to_layer1,
    warp_frequency,
)

__all__ = [
    "FP_DTYPE",
    "AnalysisOptions",
    "Chunk",
    "Coder",
    "Layer0Features",
    "Layer1Features",
    "Output",
    "RTSynthBuffer",
    "SynthesisOptions",
    "analyze",
    "analyze_chunk",
    "harmonic_analysis",
    "ifdetector_estimate",
    "lfmodel_from_rd",
    "lfmodel_period",
    "lfmodel_spectrum",
    "qifft",
    "raw",
    "spec2env",
    "spectral_mean",
    "spectrum_from_envelope",
    "synthesize",
    "synthesize_harmonic_frame",
    "synthesize_output",
    "to_layer0",
    "to_layer1",
    "warp_frequency",
]
