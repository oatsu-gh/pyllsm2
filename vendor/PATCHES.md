# Vendored source patches

Local changes to the vendored sources. Everything else matches upstream.

- libllsm2: https://github.com/Sleepwalking/libllsm2 (commit d18cdf0)
- ciglet: https://github.com/Dreamtonics/ciglet (commit 3cea4ef)

Bug fixes are marked with `/* pyllsm2 fix: <issue URL or source> */`.
Python binding changes are marked with `/* pyllsm2 modification: ... */`.

## Bug fixes

| File | Change | Upstream issue / source |
| --- | --- | --- |
| `libllsm2/coder.c` | `llsm_coder_decode_layer0`: `free(vsphse)` (memory leak) | https://github.com/Sleepwalking/libllsm2/issues/12 |
| `libllsm2/layer0.c` | `llsm_chunk_phasepropagate`: accumulate phase in double and wrap to [-pi, pi] (float precision loss on long chunks) | from bullets1234/libllsm2 181d74e |
| `libllsm2/dsputils.c` | `llsm_generate_white_noise` / `llsm_generate_bandlimited_noise`: generate the full length instead of looping a 20000-sample template (periodic noise texture) | from bullets1234/libllsm2 2c86f75 |
| `libllsm2/layer0.c` | `llsm_synthesize_harmonics` (layer-1 path): `baseidx = round(i * thop * fs)` instead of truncation (frames one sample early depending on float rounding) | pyllsm2 (no upstream issue) |
| `libllsm2/external/ciglet/ciglet.c` | `cig_spec2env`: clamp `top` to >= 1 (out-of-bounds read when `nhar <= 2`) | https://github.com/Sleepwalking/ciglet/issues/4 |

## Python binding changes

| File | Change |
| --- | --- |
| `libllsm2/llsm.h` | `llsm_hmframe.owns_vectors`; `llsm_chunk.py_*` fields (ndarray-backed views); `llsm_py_chunk_prepare_copy` declaration |
| `libllsm2/frame.c` | Harmonic frames free/copy `ampl`/`phse` only when `owns_vectors` is set |
| `libllsm2/container.c` | Chunk create/copy/delete initialize, copy and free the `py_*` storage |
