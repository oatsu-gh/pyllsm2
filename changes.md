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

## ビルド

| 変更 | commit | 影響 |
| --- | --- | --- |
| gcc/clang: `-O3 -ffast-math -fno-finite-math-only`、MSVC: `/fp:fast`。`PYLLSM2_STRICT_MATH=1` で無効 | a353b4d | ⚠ 丸め誤差程度 (特徴量 p99 で hmc 0.01、合成 SNR 約 70 dB)。約 8 % 高速 |
