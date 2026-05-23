# ASC-Art Quality Pass — Design

**Date:** 2026-05-24
**Scope:** First of three sequential mini-projects (quality → themes → web UX). This spec covers the quality pass only.

## Goal

Improve the visual fidelity of the existing ASC-Art engine without changing its public surface. The engine produces cleaner edges, picks perceptually-better palette colors, and runs leaner in the live-camera hot path. Both implementations (Python, JS) stay in lockstep — the parity contract holds.

## Motivation

- Edge detection currently samples one pixel per cell (the max-gradient pixel) and uses its raw angle. In live-camera mode this causes flicker: a small lighting change reshuffles which pixel "wins" and the chosen edge glyph snaps between angles.
- Palette quantization is RGB Euclidean. For Cyberpunk's neon palette (saturated yellows, magentas, cyans) this mispicks: a desaturated greenish-yellow region snaps to pure neon yellow when a more muted palette entry would read closer perceptually.
- The cam loop allocates a fresh `<canvas>`, a fresh `ImageData`, and a fresh `H×W` grid array per frame. Easy to pool.

## Changes

### 1. Edge angle — magnitude-weighted mean

**Replace** per-cell behavior in `sobel_per_cell` (Python) / `sobelPerCell` (JS):

| | Old | New |
|---|---|---|
| `mag` reported per cell | gradient magnitude at the single max-gradient pixel | gradient magnitude at the single max-gradient pixel *(unchanged)* |
| `angle` reported per cell | angle at the single max-gradient pixel | **magnitude-weighted circular mean** of all pixel angles in the cell |

The threshold check (`mag > edge_threshold`) still uses the max-gradient pixel — strong edges still register. Only the angle used to pick a glyph changes.

**Circular mean formula** (angles are in `[0, 180°)`, so we work in *doubled* angle space to handle wraparound, since opposite directions describe the same line):

```
for each pixel p in cell:
    m_p = sqrt(gx_p² + gy_p²)
    θ_p = atan2(gy_p, gx_p)        # radians, in [-π, π]
    accumulate:
        sum_sin += m_p * sin(2 * θ_p)
        sum_cos += m_p * cos(2 * θ_p)
mean_angle_rad = atan2(sum_sin, sum_cos) / 2
mean_angle_deg = degrees(mean_angle_rad) mod 180
```

If `sum_sin == 0 and sum_cos == 0` (uniform cell, all zero gradients), report `angle = 0` — won't matter because the cell will fail the threshold check anyway.

**Why doubled-angle:** A line at 179° and a line at 1° point in nearly the same direction (both nearly horizontal), but their raw angle mean is 90° (a vertical glyph) — wrong. Doubling brings them close (358° ≈ 2°), averaging gives ~0°, halving recovers ~0°. Standard trick for axial data.

### 2. Palette color — CIE76 ΔE in LAB

**Replace** `pick_color` / `pickColor` for `mode == "palette"`:

| | Old | New |
|---|---|---|
| Distance metric | Euclidean in RGB | Euclidean in CIE L\*a\*b\* (CIE76 ΔE) |
| Palette entries | hex strings → RGB at pick time | hex strings → RGB → **LAB at theme load**, cached |

Conversion: sRGB → linear RGB (gamma 2.2 approximation, fast) → XYZ (D65 reference) → LAB. The reference whitepoint is `Xn=0.95047, Yn=1.0, Zn=1.08883`.

Cache the palette's LAB values at theme load. This is a one-time cost per theme load; the per-cell cost is one sRGB→LAB conversion of the cell color plus N euclidean distance comparisons.

**Performance note:** sRGB→LAB per cell is ~30 float ops. At W=120, H≈60, that's 7200 cells × 30 ops = 216K ops per conversion. Negligible.

### 3. Cam loop allocation pooling (web only)

Three changes in `web/src/`:

- **`camera.js` `captureFrame`** — module-level `let off, ctx, imageData` singletons. On first call, create them; on subsequent calls, only resize if `videoEl.videoWidth`/`videoHeight` changed. Return the same `Uint8ClampedArray` reference (caller doesn't keep it past the next frame).
- **`algorithm.js` `convert`** — accept an optional `outGrid` parameter (pre-allocated `H×W` array of cell objects). When provided, mutate cells in place rather than allocating new arrays/objects.
- **`main.js` `loopCam`** — keep a module-level `camOutGrid` and pass it to `convert`. On theme/width change, reallocate.

This is a JS-only optimization. The Python algorithm's allocation profile already gets dominated by numpy ops; not worth touching.

## Parity contract

Updates required:

1. **`SPEC.md`** — sections "3. Sobel edge detection" and "5. Pick a color" rewritten to match new formulas. Document the doubled-angle trick and LAB conversion.
2. **`samples/expected/`** — regenerate the canonical grids using the new algorithm (run `scripts/generate_parity_baseline.py`).
3. **`samples/renders/`** — re-render the four showcase PNGs (matrix-landscape, matrix-portrait, cyberpunk-landscape, cyberpunk-portrait).
4. **Tests** — both `python/tests/test_parity.py` and `web/test/parity.test.js` keep their existing form; they just compare against the regenerated baseline.

The contract itself doesn't change: both implementations must still produce byte-identical grids for the same input.

## Out of scope

- Floyd-Steinberg or other dithering. Discrete glyph cells already have one symbol + one color; dithering wants subpixel resolution we don't have, and error diffusion would make parity tests fragile.
- Changing the ramp/edge glyph set, the threshold formula, the cell-grid math.
- Any web UX or new theme content.

## Testing

- **Unit tests, Python:** add `test_circular_mean_angle` (uniform-direction cell → that direction; horizontal+vertical mix weighted equally → ~45°; wraparound case 179°+1° → ~0°), `test_lab_distance_picks_perceptual_neighbor` (specifically: a muted yellow-green RGB should pick a muted palette entry over saturated neon yellow when both exist).
- **Unit tests, JS:** mirror the above in `web/test/algorithm.test.js`.
- **Parity:** existing parity tests run against regenerated baseline. If they pass, Python ↔ JS still match.
- **Visual regression:** the regenerated `samples/renders/` PNGs are the visual receipt. Eyeball them against the old ones in the PR diff — edges should look smoother, Cyberpunk should look more nuanced.

## Risks

- **LAB conversion drift between Python and JS.** Both impls must use the same gamma approximation and the same whitepoint constants to keep parity. Mitigation: extract conversion to a small named function in each, write a unit test that asserts identical LAB triples for a fixed RGB input on both sides (within float tolerance — but since both use IEEE 754 floats and identical formulas, results should be bit-exact for the same input).
- **Regenerated baseline hides regressions.** Anyone reviewing the PR will see "tests pass" but the test data changed underneath. Mitigation: the PR must include the re-rendered showcase PNGs and a brief note in the PR description pointing reviewers at the visual diff as the real check.
- **Doubled-angle is unfamiliar.** Comment the trick in code with one line — not a paragraph, just the *why*.
