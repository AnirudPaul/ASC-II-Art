# ASC-Art Algorithm Specification

This document defines the canonical algorithm and theme schema. Both the Python and JavaScript implementations must conform exactly. The shared `samples/expected/` corpus enforces parity.

## Algorithm

The conversion is a six-step pipeline.

### 1. Determine cell grid

User picks output width `W` in chars (60–200, default 120). Char cells are ~0.5 wide × 1.0 tall in monospace.

- `cell_W_px = source_width / W`
- `cell_H_px = cell_W_px × 2`
- `H = floor(source_height / cell_H_px)`

Output grid is `W × H` cells. Remainder pixels at right/bottom are cropped — every cell contains exactly `cell_W_px × cell_H_px` source pixels.

### 2. Per-cell luminance

For each cell, average RGB across its pixels, then:
`L = 0.299·R + 0.587·G + 0.114·B`, `L ∈ [0, 255]` (ITU-R BT.601).

Also retain the average RGB for step 5.

### 3. Sobel edge detection

Run a 3×3 Sobel on the grayscale source (before cell aggregation) to get `Gx`, `Gy` per pixel. Per cell:

- **Magnitude** `G_cell = max over pixels p in cell of √(Gx_p² + Gy_p²)`. Used for the threshold check.
- **Angle** `θ_cell` = magnitude-weighted circular mean of pixel angles across the cell:

  ```
  sum_sin = Σ_p  G_p · sin(2·atan2(Gy_p, Gx_p))
  sum_cos = Σ_p  G_p · cos(2·atan2(Gy_p, Gx_p))
  θ_cell  = (½ · atan2(sum_sin, sum_cos))  mod 180°
  ```

  Working in *doubled-angle* space handles the [0°, 180°) wraparound — a line at 1° and a line at 179° both describe a near-horizontal axis, and doubling makes their vector sum point the right way. If both sums are zero (uniform cell), `θ_cell = 0` (won't matter — the threshold check will reject the cell).

- `base_threshold = 80`
- `edge_threshold = base_threshold × (1 − slider_value)` where `slider_value ∈ [0, 1]`
- Cell is "edge cell" iff `G_cell > edge_threshold`.

### 4. Pick a character

If edge cell: normalize `θ` to `[0°, 180°)` and bucket:
- `[0°, 22.5°) ∪ [157.5°, 180°)` → `theme.charset.edges["0"]`
- `[22.5°, 67.5°)` → `theme.charset.edges["45"]`
- `[67.5°, 112.5°)` → `theme.charset.edges["90"]`
- `[112.5°, 157.5°)` → `theme.charset.edges["135"]`

Otherwise: `index = clamp(floor(L / 256 × len(ramp)), 0, len(ramp) − 1)`; `char = theme.charset.ramp[index]`.

### 5. Pick a color

- `color.mode == "monochrome"`: `color = theme.color.foreground`.
- `color.mode == "palette"`: convert the cell's average RGB to CIE L\*a\*b\* (sRGB D65, standard CIE 1931 transform). Pick the palette entry minimizing CIE76 ΔE — Euclidean distance in LAB space. Palette entries can be pre-converted to LAB at theme load (one-time cost).

LAB conversion: sRGB → linear RGB (gamma piecewise: `c/12.92` if `c ≤ 0.04045`, else `((c+0.055)/1.055)^2.4`) → XYZ (D65 matrix) → LAB with whitepoint `Xn=0.95047, Yn=1.00000, Zn=1.08883`. Both Python and JS implementations use bit-identical formulas and IEEE 754 doubles — outputs match exactly for any 8-bit RGB input.

### 6. Output

A 2D array `H × W` of `{ char: string, color: "#rrggbb" }`. This is the parity contract — both implementations must produce identical output for the same input.

## Theme JSON Schema

See `themes/matrix.json` and `themes/cyberpunk.json` for examples. Required fields:

- `id`, `name`, `description` (strings)
- `charset.ramp` (string, length ≥ 4, sparse → dense)
- `charset.edges` ({ "0", "45", "90", "135" } → single chars)
- `color.mode` (`"monochrome"` or `"palette"`)
- `color.background`, `color.foreground` (hex strings)
- `color.palette` (array of hex strings; required iff mode is `"palette"`)
- `postfx.glow.enabled` (bool), `postfx.glow.radius` (number), `postfx.glow.intensity` (0–1)
- `postfx.scanlines.enabled`, `postfx.scanlines.opacity`, `postfx.scanlines.spacing`
- `postfx.chromatic_aberration.enabled`, `postfx.chromatic_aberration.offset_px`
- `postfx.vignette.enabled`, `postfx.vignette.intensity`
- `postfx.grain.enabled`, `postfx.grain.intensity`
- `frame.style` (string, `"none"` in v1)
- `background_effect` (string, `"none"` or named effect)
