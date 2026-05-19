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

Run a 3×3 Sobel on the grayscale source (before cell aggregation) to get `Gx`, `Gy` per pixel. Per cell, find the pixel with the strongest gradient magnitude `G = √(Gx² + Gy²)` and record its angle `θ = atan2(Gy, Gx)`.

- `base_threshold = 80`
- `edge_threshold = base_threshold × (1 − slider_value)` where `slider_value ∈ [0, 1]`
- Cell is "edge cell" iff `G > edge_threshold`.

### 4. Pick a character

If edge cell: normalize `θ` to `[0°, 180°)` and bucket:
- `[0°, 22.5°) ∪ [157.5°, 180°)` → `theme.charset.edges["0"]`
- `[22.5°, 67.5°)` → `theme.charset.edges["45"]`
- `[67.5°, 112.5°)` → `theme.charset.edges["90"]`
- `[112.5°, 157.5°)` → `theme.charset.edges["135"]`

Otherwise: `index = clamp(floor(L / 256 × len(ramp)), 0, len(ramp) − 1)`; `char = theme.charset.ramp[index]`.

### 5. Pick a color

- `color.mode == "monochrome"`: `color = theme.color.foreground`.
- `color.mode == "palette"`: snap the cell's average RGB to nearest entry in `theme.color.palette` (Euclidean distance in RGB).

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
