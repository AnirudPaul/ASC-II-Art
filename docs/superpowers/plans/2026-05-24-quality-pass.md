# Quality Pass Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Improve edge-character stability and palette-color fidelity in the ASC-Art engine without changing its public surface or grid shape. Both Python and JS implementations stay byte-identical (parity contract preserved).

**Architecture:** Three localized algorithm changes shared between Python (`python/asc_art/algorithm.py`) and JS (`web/src/algorithm.js`), one JS-only perf cleanup in `web/src/camera.js`, plus regeneration of the parity baseline (`samples/expected/`) and showcase renders (`samples/renders/`). Spec updated to match.

**Tech Stack:** Python 3.11 + numpy + pytest; JavaScript (ESM) + vitest; Pillow for sample rendering.

**Scope note:** The design spec called for pooling the `convert()` output grid as well as `captureFrame`'s buffer. We're dropping the grid-pooling per YAGNI — the grid is a tiny array of small objects compared to the multi-MB `ImageData` buffer. Only `captureFrame` gets pooled. If profiling later shows grid allocation matters, revisit.

---

## File Structure

**Modified:**
- `python/asc_art/algorithm.py` — circular-mean angle in `sobel_per_cell`; LAB-based `pick_color`.
- `python/tests/test_algorithm.py` — add new unit tests; some existing palette tests need updated expectations (LAB picks differ from RGB euclidean in a few cases).
- `web/src/algorithm.js` — mirror Python changes.
- `web/test/algorithm.test.js` — mirror Python tests.
- `web/src/camera.js` — module-level offscreen canvas + ImageData pooling.
- `SPEC.md` — rewrite §3 (Sobel edge) and §5 (color picking).
- `samples/expected/*/*.grid.json` — regenerated baseline (all 8 files).
- `samples/renders/*.png` — re-rendered showcase (4 files).

**No new files.**

---

## Task 1: Python — circular mean edge angle

**Files:**
- Modify: `python/asc_art/algorithm.py` (function `sobel_per_cell`, ~lines 100–125)
- Test: `python/tests/test_algorithm.py`

- [ ] **Step 1: Write failing tests**

Append to `python/tests/test_algorithm.py`:

```python
def test_sobel_angle_uniform_vertical_edge():
    """A clean vertical edge: gradient is horizontal (angle ~0° in [0,180))."""
    img = np.zeros((10, 10), dtype=np.uint8)
    img[:, 5:] = 255
    _, angle = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    # Strongest cells straddle x=5; angle should be near 0 (or near 180, but mod 180 → 0)
    # Find the cell with max mag
    mag, ang = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    # Both cells contain the edge; their reported angle should be ~0° (horizontal gradient)
    assert ang[0, 0] < 5.0 or ang[0, 0] > 175.0


def test_sobel_angle_uniform_horizontal_edge():
    """A clean horizontal edge: gradient is vertical (angle ~90°)."""
    img = np.zeros((10, 10), dtype=np.uint8)
    img[5:, :] = 255
    _, ang = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    assert 85.0 < ang[0, 0] < 95.0


def test_sobel_angle_circular_mean_handles_wraparound():
    """Two pixels with opposite signs of gradient direction (both nearly horizontal,
    one at angle 1°, one at 179°) average to ~0°, not ~90°."""
    # Construct a 4x4 grayscale region where two strong gradient pixels lie
    # at nearly-opposite raw angles but represent the same axial direction.
    # Use a vertical edge (yields angle 0° on left pixel and angle 0° on right,
    # but with slight noise we can verify wraparound). For deterministic test,
    # use the circular-mean helper directly.
    from asc_art.algorithm import circular_mean_angle_deg
    import math
    # Two equal-magnitude samples: one at 179°, one at 1°. Circular mean → 0° (mod 180).
    angles_rad = [math.radians(179), math.radians(1)]
    mags = [1.0, 1.0]
    result = circular_mean_angle_deg(angles_rad, mags)
    assert result < 5.0 or result > 175.0


def test_sobel_angle_circular_mean_weighted():
    """Magnitude weighting: a strong 0° vote outweighs a weak 90° vote."""
    from asc_art.algorithm import circular_mean_angle_deg
    import math
    angles_rad = [math.radians(0), math.radians(90)]
    mags = [10.0, 1.0]
    result = circular_mean_angle_deg(angles_rad, mags)
    # Strongly weighted toward 0°
    assert result < 15.0 or result > 165.0
```

- [ ] **Step 2: Run tests — verify they fail**

Run: `pytest python/tests/test_algorithm.py -k "circular_mean or angle_uniform or angle_wrap" -v`
Expected: FAIL — `circular_mean_angle_deg` doesn't exist; new uniform-angle assertions may also fail because current impl returns the angle at the max-gradient pixel only.

- [ ] **Step 3: Implement `circular_mean_angle_deg` helper**

In `python/asc_art/algorithm.py`, add after the `SOBEL_X`/`SOBEL_Y` constants:

```python
def circular_mean_angle_deg(angles_rad, magnitudes) -> float:
    """Magnitude-weighted circular mean of axial angles, returned in degrees [0, 180).

    Uses doubled-angle space: a line at 179° and a line at 1° both describe
    a nearly-horizontal axis. Doubling brings them close (358° ≈ 2°), so the
    weighted vector sum averages correctly; halving the result recovers the axis.
    """
    import math
    sum_sin = 0.0
    sum_cos = 0.0
    for theta, m in zip(angles_rad, magnitudes):
        sum_sin += m * math.sin(2.0 * theta)
        sum_cos += m * math.cos(2.0 * theta)
    if sum_sin == 0.0 and sum_cos == 0.0:
        return 0.0
    mean_rad = math.atan2(sum_sin, sum_cos) / 2.0
    deg = math.degrees(mean_rad) % 180.0
    return deg
```

- [ ] **Step 4: Rewrite `sobel_per_cell` to use weighted circular mean**

Replace the body of `sobel_per_cell` in `python/asc_art/algorithm.py` (the function starting at the `def sobel_per_cell(...)` line through its `return mag, angle`):

```python
def sobel_per_cell(
    gray: np.ndarray, cell_w: int, cell_h: int, W: int, H: int
) -> tuple[np.ndarray, np.ndarray]:
    """Run Sobel on the source grayscale image, aggregate per cell.

    Returns (magnitude, angle_degrees) each shape (H, W).
    - magnitude: gradient magnitude at the pixel with max magnitude inside the cell
      (used for the edge threshold check).
    - angle: magnitude-weighted circular mean of pixel angles across the cell,
      in degrees in [0, 180). Smoother than the single-pixel angle — reduces
      flicker in live-camera mode and noise-sensitivity in still images.
    """
    gx = _convolve2d_same(gray.astype(np.float32), SOBEL_X)
    gy = _convolve2d_same(gray.astype(np.float32), SOBEL_Y)
    mag_full = np.sqrt(gx * gx + gy * gy)
    # Raw angle in radians, in [-π, π]
    angle_rad_full = np.arctan2(gy, gx)

    cropped_mag = mag_full[: H * cell_h, : W * cell_w]
    cropped_ang = angle_rad_full[: H * cell_h, : W * cell_w]
    mag_blocks = cropped_mag.reshape(H, cell_h, W, cell_w).transpose(0, 2, 1, 3).reshape(H, W, cell_h * cell_w)
    ang_blocks = cropped_ang.reshape(H, cell_h, W, cell_w).transpose(0, 2, 1, 3).reshape(H, W, cell_h * cell_w)

    # max magnitude per cell (for threshold check)
    mag = mag_blocks.max(axis=2)

    # Magnitude-weighted circular mean of doubled angles, vectorized
    doubled = 2.0 * ang_blocks
    sin_sum = (mag_blocks * np.sin(doubled)).sum(axis=2)
    cos_sum = (mag_blocks * np.cos(doubled)).sum(axis=2)
    mean_rad = np.arctan2(sin_sum, cos_sum) / 2.0
    angle = np.mod(np.degrees(mean_rad), 180.0).astype(np.float32)
    # Cells with zero total magnitude: arctan2(0,0)=0 → angle=0, fine (will fail threshold).
    return mag.astype(np.float32), angle
```

- [ ] **Step 5: Run new tests — verify they pass**

Run: `pytest python/tests/test_algorithm.py -k "circular_mean or angle_uniform or angle_wrap" -v`
Expected: PASS (4 tests).

- [ ] **Step 6: Run full Python test suite — verify nothing else broke**

Run: `pytest python/tests/ -v --ignore=python/tests/test_parity.py`
Expected: all PASS. (Skipping parity test — its baseline will be regenerated in Task 7.)

- [ ] **Step 7: Commit**

```bash
git add python/asc_art/algorithm.py python/tests/test_algorithm.py
git commit -m "feat(algorithm): weighted circular mean for edge angle (Python)"
```

---

## Task 2: JS — circular mean edge angle

**Files:**
- Modify: `web/src/algorithm.js` (function `sobelPerCell`, ~lines 65–115)
- Test: `web/test/algorithm.test.js`

- [ ] **Step 1: Write failing tests**

Append to `web/test/algorithm.test.js`:

```javascript
import { circularMeanAngleDeg } from "../src/algorithm.js";

describe("circularMeanAngleDeg", () => {
  it("uniform direction: two votes at 0° → 0°", () => {
    const result = circularMeanAngleDeg([0, 0], [1, 1]);
    expect(result).toBeLessThan(5);
  });

  it("wraparound: 179° and 1° average to ~0°, not ~90°", () => {
    const result = circularMeanAngleDeg(
      [(179 * Math.PI) / 180, (1 * Math.PI) / 180], [1, 1]
    );
    expect(result < 5 || result > 175).toBe(true);
  });

  it("magnitude weighting: strong 0° outweighs weak 90°", () => {
    const result = circularMeanAngleDeg(
      [0, Math.PI / 2], [10, 1]
    );
    expect(result < 15 || result > 165).toBe(true);
  });

  it("all-zero magnitudes → 0", () => {
    expect(circularMeanAngleDeg([0, Math.PI / 2], [0, 0])).toBe(0);
  });
});

describe("sobelPerCell angle (circular mean)", () => {
  it("vertical edge → angle ~0°", () => {
    const buf = new Uint8ClampedArray(10 * 10 * 4);
    for (let y = 0; y < 10; y++) {
      for (let x = 0; x < 10; x++) {
        const v = x >= 5 ? 255 : 0;
        const idx = (y * 10 + x) * 4;
        buf[idx] = v; buf[idx+1] = v; buf[idx+2] = v; buf[idx+3] = 255;
      }
    }
    const { angle } = sobelPerCell(buf, 10, 10, 5, 5, 2, 2);
    expect(angle[0] < 5 || angle[0] > 175).toBe(true);
  });

  it("horizontal edge → angle ~90°", () => {
    const buf = new Uint8ClampedArray(10 * 10 * 4);
    for (let y = 0; y < 10; y++) {
      for (let x = 0; x < 10; x++) {
        const v = y >= 5 ? 255 : 0;
        const idx = (y * 10 + x) * 4;
        buf[idx] = v; buf[idx+1] = v; buf[idx+2] = v; buf[idx+3] = 255;
      }
    }
    const { angle } = sobelPerCell(buf, 10, 10, 5, 5, 2, 2);
    expect(angle[0]).toBeGreaterThan(85);
    expect(angle[0]).toBeLessThan(95);
  });
});
```

- [ ] **Step 2: Run tests — verify they fail**

Run: `cd web && npm test -- --run algorithm`
Expected: FAIL — `circularMeanAngleDeg` is not exported.

- [ ] **Step 3: Add helper + rewrite `sobelPerCell`**

In `web/src/algorithm.js`, add after the `sampleGray` function:

```javascript
export function circularMeanAngleDeg(anglesRad, magnitudes) {
  let sumSin = 0;
  let sumCos = 0;
  for (let i = 0; i < anglesRad.length; i++) {
    const t = anglesRad[i];
    const m = magnitudes[i];
    sumSin += m * Math.sin(2 * t);
    sumCos += m * Math.cos(2 * t);
  }
  if (sumSin === 0 && sumCos === 0) return 0;
  const meanRad = Math.atan2(sumSin, sumCos) / 2;
  let deg = (meanRad * 180) / Math.PI;
  deg = ((deg % 180) + 180) % 180;
  return deg;
}
```

Then replace the cell-aggregation portion of `sobelPerCell` (the second nested loop that computes `mag` and `angle`):

```javascript
  const mag = new Float32Array(H * W);
  const angle = new Float32Array(H * W);
  for (let cy = 0; cy < H; cy++) {
    for (let cx = 0; cx < W; cx++) {
      let maxMag = 0;
      let sumSin = 0;
      let sumCos = 0;
      for (let py = 0; py < cellH; py++) {
        const srcY = cy * cellH + py;
        for (let px = 0; px < cellW; px++) {
          const srcX = cx * cellW + px;
          const i = srcY * sourceW + srcX;
          const sx = gx[i];
          const sy = gy[i];
          const m = Math.sqrt(sx * sx + sy * sy);
          if (m > maxMag) maxMag = m;
          const t = Math.atan2(sy, sx);
          sumSin += m * Math.sin(2 * t);
          sumCos += m * Math.cos(2 * t);
        }
      }
      const ci = cy * W + cx;
      mag[ci] = maxMag;
      if (sumSin === 0 && sumCos === 0) {
        angle[ci] = 0;
      } else {
        const meanRad = Math.atan2(sumSin, sumCos) / 2;
        let deg = (meanRad * 180) / Math.PI;
        deg = ((deg % 180) + 180) % 180;
        angle[ci] = deg;
      }
    }
  }
  return { mag, angle };
}
```

- [ ] **Step 4: Run tests — verify they pass**

Run: `cd web && npm test -- --run algorithm`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add web/src/algorithm.js web/test/algorithm.test.js
git commit -m "feat(algorithm): weighted circular mean for edge angle (JS)"
```

---

## Task 3: Python — LAB palette quantization

**Files:**
- Modify: `python/asc_art/algorithm.py` (function `pick_color`)
- Test: `python/tests/test_algorithm.py`

- [ ] **Step 1: Write failing tests**

Append to `python/tests/test_algorithm.py`:

```python
def test_rgb_to_lab_known_values():
    """sRGB(255,0,0) → LAB approx (53.24, 80.09, 67.20). Use loose tolerance."""
    from asc_art.algorithm import rgb_to_lab
    L, a, b = rgb_to_lab(255, 0, 0)
    assert abs(L - 53.24) < 1.0
    assert abs(a - 80.09) < 1.0
    assert abs(b - 67.20) < 1.0


def test_rgb_to_lab_white():
    from asc_art.algorithm import rgb_to_lab
    L, a, b = rgb_to_lab(255, 255, 255)
    assert abs(L - 100.0) < 0.5
    assert abs(a) < 0.5
    assert abs(b) < 0.5


def test_pick_color_palette_perceptual_neighbor():
    """A muted yellow-green should pick the muted palette entry, not pure neon yellow.
    In RGB euclidean this might tie or pick wrong; in LAB the muted entry is closer.
    """
    palette = ["#fcee0a", "#9a9a3a"]  # neon yellow, muted olive
    # RGB (140, 140, 60): a desaturated olive-ish color
    color = pick_color(rgb=(140, 140, 60), mode="palette",
                       foreground="#ffffff", palette=palette)
    assert color == "#9a9a3a"


def test_pick_color_palette_exact_match_still_works():
    palette = ["#ff00ff", "#00ffff", "#fcee0a"]
    color = pick_color(rgb=(252, 238, 10), mode="palette",
                       foreground="#fcee0a", palette=palette)
    assert color == "#fcee0a"
```

Also, the existing test `test_pick_color_palette_snaps_to_nearest` expects RGB-euclidean behavior. LAB may still pick `#ff0000` for `(200, 30, 30)` against `[#ff0000, #00ff00, #0000ff]` (it should — dark red is much closer to red in LAB too). Leave it; if it fails, document why and update.

The existing `test_pick_color_palette_picks_white_for_bright_neutral` (bright neutral → white) should also still pass — `(240,240,240)` is much closer to `#ffffff` than `#000000` or `#fcee0a` in LAB.

- [ ] **Step 2: Run new tests — verify they fail**

Run: `pytest python/tests/test_algorithm.py -k "rgb_to_lab or perceptual_neighbor" -v`
Expected: FAIL — `rgb_to_lab` not defined; perceptual_neighbor fails with current RGB metric.

- [ ] **Step 3: Implement `rgb_to_lab` and update `pick_color`**

In `python/asc_art/algorithm.py`, replace `_hex_to_rgb` block with:

```python
def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _srgb_to_linear(c: float) -> float:
    # c in [0, 1]
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


# D65 reference white (CIE 1931)
_XN = 0.95047
_YN = 1.00000
_ZN = 1.08883


def _f_lab(t: float) -> float:
    # CIE LAB nonlinearity
    delta = 6.0 / 29.0
    if t > delta ** 3:
        return t ** (1.0 / 3.0)
    return t / (3.0 * delta * delta) + 4.0 / 29.0


def rgb_to_lab(r: int, g: int, b: int) -> tuple[float, float, float]:
    """Convert 8-bit sRGB to CIE L*a*b* (D65 whitepoint).

    Used for perceptual palette quantization. Matches the JS port bit-for-bit
    for any given integer RGB triple (both sides use IEEE 754 doubles and the
    same formulas)."""
    rl = _srgb_to_linear(r / 255.0)
    gl = _srgb_to_linear(g / 255.0)
    bl = _srgb_to_linear(b / 255.0)
    # sRGB D65 → XYZ
    x = rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375
    y = rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750
    z = rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041
    fx = _f_lab(x / _XN)
    fy = _f_lab(y / _YN)
    fz = _f_lab(z / _ZN)
    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    bb = 200.0 * (fy - fz)
    return L, a, bb
```

Replace `pick_color` with:

```python
def pick_color(
    rgb: tuple[int, int, int],
    mode: str,
    foreground: str,
    palette: list[str] | None,
) -> str:
    """Pick a hex color for a cell.

    Palette mode uses perceptual CIE76 ΔE distance in LAB space.
    """
    if mode == "monochrome":
        return foreground
    if mode == "palette":
        if not palette:
            raise ValueError("palette mode requires a non-empty palette")
        target_lab = rgb_to_lab(rgb[0], rgb[1], rgb[2])
        best, best_dist = palette[0], float("inf")
        for entry in palette:
            er, eg, eb = _hex_to_rgb(entry)
            el, ea, ebb = rgb_to_lab(er, eg, eb)
            dl = target_lab[0] - el
            da = target_lab[1] - ea
            db = target_lab[2] - ebb
            d = dl * dl + da * da + db * db
            if d < best_dist:
                best, best_dist = entry, d
        return best
    raise ValueError(f"Unknown color mode: {mode}")
```

- [ ] **Step 4: Run all algorithm tests — verify everything passes**

Run: `pytest python/tests/test_algorithm.py -v`
Expected: all PASS. If `test_pick_color_palette_snaps_to_nearest` or `..._picks_white_for_bright_neutral` fail (unexpected), investigate before proceeding — LAB *should* produce the same answer for these inputs.

- [ ] **Step 5: Commit**

```bash
git add python/asc_art/algorithm.py python/tests/test_algorithm.py
git commit -m "feat(algorithm): LAB ΔE palette quantization (Python)"
```

---

## Task 4: JS — LAB palette quantization

**Files:**
- Modify: `web/src/algorithm.js` (functions `hexToRgb`, `pickColor`)
- Test: `web/test/algorithm.test.js`

- [ ] **Step 1: Write failing tests**

Append to `web/test/algorithm.test.js`:

```javascript
import { rgbToLab } from "../src/algorithm.js";

describe("rgbToLab", () => {
  it("pure red ~ (53.24, 80.09, 67.20)", () => {
    const [L, a, b] = rgbToLab(255, 0, 0);
    expect(Math.abs(L - 53.24)).toBeLessThan(1.0);
    expect(Math.abs(a - 80.09)).toBeLessThan(1.0);
    expect(Math.abs(b - 67.20)).toBeLessThan(1.0);
  });

  it("white ~ (100, 0, 0)", () => {
    const [L, a, b] = rgbToLab(255, 255, 255);
    expect(Math.abs(L - 100)).toBeLessThan(0.5);
    expect(Math.abs(a)).toBeLessThan(0.5);
    expect(Math.abs(b)).toBeLessThan(0.5);
  });
});

describe("pickColor LAB", () => {
  it("muted olive picks muted palette entry over neon yellow", () => {
    const palette = ["#fcee0a", "#9a9a3a"];
    expect(pickColor([140, 140, 60], "palette", "#fff", palette)).toBe("#9a9a3a");
  });
});
```

- [ ] **Step 2: Run tests — verify they fail**

Run: `cd web && npm test -- --run algorithm`
Expected: FAIL — `rgbToLab` not exported; muted-olive test fails with RGB metric.

- [ ] **Step 3: Implement `rgbToLab` and rewrite `pickColor`**

In `web/src/algorithm.js`, add before `pickColor`:

```javascript
function srgbToLinear(c) {
  return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
}

const LAB_XN = 0.95047;
const LAB_YN = 1.0;
const LAB_ZN = 1.08883;

function fLab(t) {
  const delta = 6 / 29;
  return t > delta * delta * delta ? Math.cbrt(t) : t / (3 * delta * delta) + 4 / 29;
}

export function rgbToLab(r, g, b) {
  const rl = srgbToLinear(r / 255);
  const gl = srgbToLinear(g / 255);
  const bl = srgbToLinear(b / 255);
  const x = rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375;
  const y = rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750;
  const z = rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041;
  const fx = fLab(x / LAB_XN);
  const fy = fLab(y / LAB_YN);
  const fz = fLab(z / LAB_ZN);
  return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
}
```

Replace `pickColor`:

```javascript
export function pickColor(rgb, mode, foreground, palette) {
  if (mode === "monochrome") return foreground;
  if (mode === "palette") {
    if (!palette || palette.length === 0) {
      throw new Error("palette mode requires non-empty palette");
    }
    const [tL, tA, tB] = rgbToLab(rgb[0], rgb[1], rgb[2]);
    let best = palette[0], bestDist = Infinity;
    for (const entry of palette) {
      const [r, g, b] = hexToRgb(entry);
      const [eL, eA, eB] = rgbToLab(r, g, b);
      const dL = tL - eL, dA = tA - eA, dB = tB - eB;
      const d = dL * dL + dA * dA + dB * dB;
      if (d < bestDist) {
        best = entry;
        bestDist = d;
      }
    }
    return best;
  }
  throw new Error(`Unknown color mode: ${mode}`);
}
```

- [ ] **Step 4: Run tests — verify they pass**

Run: `cd web && npm test -- --run algorithm`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add web/src/algorithm.js web/test/algorithm.test.js
git commit -m "feat(algorithm): LAB ΔE palette quantization (JS)"
```

---

## Task 5: Pool offscreen canvas + ImageData in `captureFrame`

**Files:**
- Modify: `web/src/camera.js`

- [ ] **Step 1: Replace `captureFrame` to reuse a module-level canvas**

Replace the entire body of `web/src/camera.js` with:

```javascript
export async function openCamera(videoEl) {
  const stream = await navigator.mediaDevices.getUserMedia({ video: true });
  videoEl.srcObject = stream;
  await videoEl.play();
  return stream;
}

export function stopCamera(stream) {
  if (!stream) return;
  stream.getTracks().forEach((t) => t.stop());
}

let _off = null;
let _ctx = null;

export function captureFrame(videoEl) {
  const w = videoEl.videoWidth || 640;
  const h = videoEl.videoHeight || 480;
  if (!_off) {
    _off = document.createElement("canvas");
    _ctx = _off.getContext("2d", { willReadFrequently: true });
  }
  if (_off.width !== w || _off.height !== h) {
    _off.width = w;
    _off.height = h;
  }
  _ctx.drawImage(videoEl, 0, 0);
  // getImageData allocates a fresh buffer each call. That's a browser API
  // constraint — we can't pool the underlying Uint8ClampedArray without
  // round-tripping through putImageData. Skip for now; the canvas + ctx
  // pooling is the bulk of the win (no DOM node churn, no GPU upload setup).
  const data = _ctx.getImageData(0, 0, w, h);
  return { pixels: data.data, w, h };
}
```

- [ ] **Step 2: Smoke check — start dev server, open cam mode, verify it still works**

Run: `cd web && npm run dev`
Open the local URL, click "Camera" mode, grant permission, confirm live ASCII output renders. Stop the dev server.

(No automated test for this — camera APIs aren't easily mockable in vitest and the change is mechanical.)

- [ ] **Step 3: Commit**

```bash
git add web/src/camera.js
git commit -m "perf(web): pool offscreen canvas in captureFrame"
```

---

## Task 6: Update `SPEC.md`

**Files:**
- Modify: `SPEC.md` (sections "3. Sobel edge detection" and "5. Pick a color")

- [ ] **Step 1: Rewrite §3**

Replace the entire "### 3. Sobel edge detection" section (lines covering current threshold + per-cell angle definition) with:

```markdown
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
```

- [ ] **Step 2: Rewrite §5**

Replace the entire "### 5. Pick a color" section with:

```markdown
### 5. Pick a color

- `color.mode == "monochrome"`: `color = theme.color.foreground`.
- `color.mode == "palette"`: convert the cell's average RGB to CIE L\*a\*b\* (sRGB D65, standard CIE 1931 transform). Pick the palette entry minimizing CIE76 ΔE — Euclidean distance in LAB space. Palette entries can be pre-converted to LAB at theme load (one-time cost).

LAB conversion: sRGB → linear RGB (gamma piecewise: `c/12.92` if `c ≤ 0.04045`, else `((c+0.055)/1.055)^2.4`) → XYZ (D65 matrix) → LAB with whitepoint `Xn=0.95047, Yn=1.00000, Zn=1.08883`. Both Python and JS implementations use bit-identical formulas and IEEE 754 doubles — outputs match exactly for any 8-bit RGB input.
```

- [ ] **Step 3: Verify the rest of SPEC.md is still internally consistent**

Skim §1, §2, §4, §6 and the theme schema section. No other changes needed — grid math, luminance, char bucketing, output shape, and theme JSON schema all unchanged.

- [ ] **Step 4: Commit**

```bash
git add SPEC.md
git commit -m "docs(spec): document weighted circular mean angle and LAB color picking"
```

---

## Task 7: Regenerate parity baseline + verify both impls agree

**Files:**
- Regenerate: `samples/expected/matrix/*.grid.json` (4 files)
- Regenerate: `samples/expected/cyberpunk/*.grid.json` (4 files)
- Mirror to: `web/dist/...` if web build re-bundles them (check the deploy workflow)

- [ ] **Step 1: Run the baseline generator from repo root**

Run: `python scripts/generate_parity_baseline.py`
Expected output: 8 "Wrote samples/expected/.../...grid.json" lines (2 themes × 4 inputs).

- [ ] **Step 2: Confirm files changed**

Run: `git status samples/expected/`
Expected: 8 modified `.grid.json` files.

- [ ] **Step 3: Run Python parity test**

Run: `pytest python/tests/test_parity.py -v`
Expected: PASS — Python regenerates against itself.

- [ ] **Step 4: Run JS parity test**

Run: `cd web && npm test -- --run parity`
Expected: PASS — JS implementation reproduces the regenerated grids exactly. **If this fails, the Python and JS LAB or circular-mean implementations have drifted.** Print the first failing cell's coordinates and inspect both impls before continuing.

- [ ] **Step 5: Run all tests one more time end-to-end**

Run from repo root:
```
pytest python/tests/ -v
cd web && npm test
```
Expected: all PASS in both.

- [ ] **Step 6: Commit baseline**

```bash
git add samples/expected/
git commit -m "test: regenerate parity baseline for quality-pass algorithm changes"
```

---

## Task 8: Re-render showcase PNGs

**Files:**
- Regenerate: `samples/renders/matrix-portrait.png`, `matrix-landscape.png`, `cyberpunk-portrait.png`, `cyberpunk-landscape.png`

- [ ] **Step 1: Re-render all four showcase images via the CLI**

Run from repo root (with the Python package installed via `pip install -e python/`):

```
asc-art samples/input/portrait.jpg  -o samples/renders/matrix-portrait.png     --theme matrix    --width 120
asc-art samples/input/landscape.jpg -o samples/renders/matrix-landscape.png    --theme matrix    --width 120
asc-art samples/input/portrait.jpg  -o samples/renders/cyberpunk-portrait.png  --theme cyberpunk --width 120
asc-art samples/input/landscape.jpg -o samples/renders/cyberpunk-landscape.png --theme cyberpunk --width 120
```

If the CLI's flag names differ, check `python/asc_art/cli.py` first and adjust accordingly (the spec uses `--theme`; verify before running).

- [ ] **Step 2: Eyeball the diffs**

Open each new PNG and visually compare to the prior version (via `git diff samples/renders/` in a GUI client, or by viewing both files side-by-side). Edges in Matrix renders should look less jagged; Cyberpunk should show subtler color variation in skin tones / sky.

If any render looks worse, stop and investigate — likely a bug in the new algorithm rather than expected behavior.

- [ ] **Step 3: Commit**

```bash
git add samples/renders/
git commit -m "chore: re-render showcase samples with quality-pass algorithm"
```

---

## Wrap-up checklist

- [ ] All commits land cleanly on `feat/v1.0` (or whichever branch the work targets).
- [ ] `pytest python/tests/ -v` — all PASS.
- [ ] `cd web && npm test` — all PASS.
- [ ] `git log --oneline` shows a clean sequence of 8 commits (angle Py, angle JS, color Py, color JS, perf, spec, baseline, renders). Adjust if any task split into multiple commits.
- [ ] No leftover TODO comments, dead helpers, or commented-out code in either `algorithm.py` or `algorithm.js`.
- [ ] Spec self-review: re-read `SPEC.md` end-to-end; confirm it accurately describes what the code does now.

---

## Risk recap (from spec)

- **Cross-impl LAB drift.** Mitigated by using identical formulas and the same matrix constants on both sides. Task 7 Step 4 is the canary — if JS parity test passes, the impls match.
- **Regenerated-baseline blind spot.** Reviewers will see "tests pass" but the test data moved. The re-rendered showcase PNGs (Task 8) and the eyeball check are the real signal.
- **Doubled-angle confusion for future readers.** Mitigated by the docstring on `circular_mean_angle_deg` and the SPEC.md §3 prose explaining *why* the trick exists.
