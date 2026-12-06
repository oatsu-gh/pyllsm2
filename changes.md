# Changes from upstream

- 比較元: [yjzxkxdn/Python-Wrapper-for-Llsm2-Vocoder](https://github.com/yjzxkxdn/Python-Wrapper-for-Llsm2-Vocoder) 63b17e6
- 比較先: この repo の `dev`
- ⚠ = 出力が変わる変更

## Python / binding

| 変更 | commit | 影響 |
| --- | --- | --- |
| `python_compat.c` の関数を cffi の source にも宣言 (clang / GCC 14+ で C99 ビルド可) | 8112d26 | ビルドのみ |
| harmonic / vector setter の use-after-free 修正 (入力を先に copy) | 8112d26 | ⚠ 従来は先頭要素が壊れることがあった |
| ruff / ty 対応、型注釈、`.pyi` 再生成、Python >= 3.12 | a43bbe2, 168e78e | なし |
| 雑音モデル (psd, edc, eenv, psdres) を numpy property で公開 | 92f3e90 | API 追加のみ |

## vendor (libllsm2 / ciglet)

詳細は [vendor/PATCHES.md](vendor/PATCHES.md)。

| 変更 | commit | 影響 |
| --- | --- | --- |
| ciglet を Dreamtonics/ciglet 3cea4ef + #4 修正に更新 | a1ced4c | ⚠ `nhar <= 2` の包絡のみ (従来は範囲外読み出し) |
| `llsm_coder_decode_layer0` のメモリリーク修正 (libllsm2 #12) | 65e2129 | なし |
| `llsm_chunk_phasepropagate`: 位相を double で累積して wrap (bullets1234/libllsm2) | 0808776 | ⚠ 長い chunk の合成音 (位相誤差が減る) |
| 雑音を 20000 sample テンプレートのループでなく全長生成 (bullets1234/libllsm2) | d9d5895 | ⚠ 雑音成分 (同じ seed でも別の波形、周期性が消える、合成が約 5 % 遅くなる) |
| `llsm_synthesize_harmonics` (layer-1 経路) のフレーム位置 `i * thop * fs` を切り捨てでなく round | f905ec6 | ⚠ layer-1 経路の合成音 (従来は float 丸め次第でフレームが 1 sample 前にずれた。strict ビルドで約 23 % のフレーム、fast ビルドでも `float32(thop) * fs` が整数をわずかに下回る設定で全フレーム。strict/fast 間 SNR 18.6 → 87 dB) |

## vendor/libllsm2 の本家 (Sleepwalking/libllsm2 d18cdf0) との違い

| ファイル | 違い |
| --- | --- |
| `coder.c` | #12 メモリリーク修正 |
| `layer0.c` | `llsm_chunk_phasepropagate` の double 累積 + wrap、layer-1 合成の `baseidx` を round |
| `dsputils.c` | 雑音を全長生成 (20000 sample テンプレートのループを廃止) |
| `llsm.h` / `frame.c` / `container.c` | Python binding 用 (`owns_vectors`、`py_*` フィールド)。合成結果には影響しない |
| `external/ciglet/` | 本家は外部の ciglet (makefile の `CIGLET_PREFIX`) を参照。Dreamtonics/ciglet 3cea4ef + #4 修正を同梱 |
| 削除 | `makefile`, `libllsm2.vcxproj`, `doxyfile`, `test/`, `NOTE`, `README.md` (ビルドは `src/pyllsm2/_build.py`) |

## ビルド

| 変更 | commit | 影響 |
| --- | --- | --- |
| gcc/clang: `-O3 -ffast-math -fno-finite-math-only`、MSVC: `/fp:fast`。`PYLLSM2_STRICT_MATH=1` で無効 | a353b4d | ⚠ 丸め誤差程度 (特徴量 p99 で hmc 0.01、合成 SNR 約 70 dB)。約 8 % 高速 |
