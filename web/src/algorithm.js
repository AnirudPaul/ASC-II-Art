// ASC-Art algorithm — JS port. Matches python/asc_art/algorithm.py exactly.

export function computeCellDims(sourceW, sourceH, W) {
  const cellW = Math.floor(sourceW / W);
  const cellH = cellW * 2;
  const H = Math.floor(sourceH / cellH);
  return { cellW, cellH, H };
}

// pixels is a Uint8ClampedArray of length sourceW * sourceH * 4 (RGBA).
// Returns { lum: Uint8Array (H*W), color: Uint8Array (H*W*3) }
export function cellLuminanceAndColor(pixels, sourceW, sourceH, cellW, cellH, W, H) {
  const lum = new Uint8Array(H * W);
  const color = new Uint8Array(H * W * 3);
  const cellPixCount = cellW * cellH;

  for (let cy = 0; cy < H; cy++) {
    for (let cx = 0; cx < W; cx++) {
      let rSum = 0, gSum = 0, bSum = 0;
      for (let py = 0; py < cellH; py++) {
        const srcY = cy * cellH + py;
        const rowStart = srcY * sourceW * 4;
        for (let px = 0; px < cellW; px++) {
          const srcX = cx * cellW + px;
          const idx = rowStart + srcX * 4;
          rSum += pixels[idx];
          gSum += pixels[idx + 1];
          bSum += pixels[idx + 2];
        }
      }
      const r = Math.floor(rSum / cellPixCount);
      const g = Math.floor(gSum / cellPixCount);
      const b = Math.floor(bSum / cellPixCount);
      const ci = (cy * W + cx) * 3;
      color[ci] = r;
      color[ci + 1] = g;
      color[ci + 2] = b;
      lum[cy * W + cx] = Math.floor(0.299 * r + 0.587 * g + 0.114 * b);
    }
  }
  return { lum, color };
}

// Build grayscale buffer from RGBA. Returns Float32Array of length sourceW*sourceH.
// Applies uint8 truncation to match Python: (0.299*R + 0.587*G + 0.114*B).astype(np.uint8)
function rgbaToGray(pixels, sourceW, sourceH) {
  const out = new Float32Array(sourceW * sourceH);
  for (let i = 0, j = 0; i < pixels.length; i += 4, j++) {
    // Match Python: uint8 truncation of the float result
    out[j] = Math.floor(0.299 * pixels[i] + 0.587 * pixels[i + 1] + 0.114 * pixels[i + 2]);
  }
  return out;
}

// Sample gray at (x, y), with edge-padding (clamp to image bounds).
// Matches Python's np.pad(mode="edge") behavior.
function sampleGray(gray, sourceW, sourceH, x, y) {
  const xi = x < 0 ? 0 : (x >= sourceW ? sourceW - 1 : x);
  const yi = y < 0 ? 0 : (y >= sourceH ? sourceH - 1 : y);
  return gray[yi * sourceW + xi];
}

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

// Per-cell max gradient magnitude and its angle (in [0, 180) degrees).
// Edge-padded so uniform regions yield zero gradient (matches Python).
export function sobelPerCell(pixels, sourceW, sourceH, cellW, cellH, W, H) {
  const gray = rgbaToGray(pixels, sourceW, sourceH);
  const gx = new Float32Array(sourceW * sourceH);
  const gy = new Float32Array(sourceW * sourceH);

  for (let y = 0; y < sourceH; y++) {
    for (let x = 0; x < sourceW; x++) {
      // Sobel X kernel: [-1,0,1, -2,0,2, -1,0,1]
      // Sobel Y kernel: [-1,-2,-1, 0,0,0, 1,2,1]
      const p00 = sampleGray(gray, sourceW, sourceH, x - 1, y - 1);
      const p10 = sampleGray(gray, sourceW, sourceH, x,     y - 1);
      const p20 = sampleGray(gray, sourceW, sourceH, x + 1, y - 1);
      const p01 = sampleGray(gray, sourceW, sourceH, x - 1, y);
      const p21 = sampleGray(gray, sourceW, sourceH, x + 1, y);
      const p02 = sampleGray(gray, sourceW, sourceH, x - 1, y + 1);
      const p12 = sampleGray(gray, sourceW, sourceH, x,     y + 1);
      const p22 = sampleGray(gray, sourceW, sourceH, x + 1, y + 1);
      const sx = -p00 + p20 - 2 * p01 + 2 * p21 - p02 + p22;
      const sy = -p00 - 2 * p10 - p20 + p02 + 2 * p12 + p22;
      const idx = y * sourceW + x;
      gx[idx] = sx;
      gy[idx] = sy;
    }
  }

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

const BASE_EDGE_THRESHOLD = 80.0;

export function pickChar(luminance, isEdge, angle, ramp, edges) {
  if (isEdge) {
    let a = ((angle % 180) + 180) % 180;
    if (a < 22.5 || a >= 157.5) return edges["0"];
    if (a < 67.5) return edges["45"];
    if (a < 112.5) return edges["90"];
    return edges["135"];
  }
  const n = ramp.length;
  let idx = Math.floor((luminance / 256) * n);
  if (idx < 0) idx = 0;
  if (idx >= n) idx = n - 1;
  return ramp[idx];
}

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

function hexToRgb(hex) {
  const h = hex.replace("#", "");
  return [
    parseInt(h.slice(0, 2), 16),
    parseInt(h.slice(2, 4), 16),
    parseInt(h.slice(4, 6), 16),
  ];
}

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

export function convert(pixels, sourceW, sourceH, theme, width, edgeSensitivity) {
  const { cellW, cellH, H } = computeCellDims(sourceW, sourceH, width);
  if (H === 0) {
    throw new Error(`Image too small for width=${width}: yields zero rows`);
  }
  const { lum, color } = cellLuminanceAndColor(
    pixels, sourceW, sourceH, cellW, cellH, width, H
  );
  const { mag, angle } = sobelPerCell(
    pixels, sourceW, sourceH, cellW, cellH, width, H
  );
  const edgeThreshold = BASE_EDGE_THRESHOLD * (1 - edgeSensitivity);

  const ramp = theme.charset.ramp;
  const edges = theme.charset.edges;
  const mode = theme.color.mode;
  const fg = theme.color.foreground;
  const palette = theme.color.palette;

  const grid = [];
  for (let y = 0; y < H; y++) {
    const row = [];
    for (let x = 0; x < width; x++) {
      const i = y * width + x;
      const isEdge = mag[i] > edgeThreshold;
      const ch = pickChar(lum[i], isEdge, angle[i], ramp, edges);
      const ci = i * 3;
      const col = pickColor(
        [color[ci], color[ci + 1], color[ci + 2]], mode, fg, palette
      );
      row.push({ char: ch, color: col });
    }
    grid.push(row);
  }
  return grid;
}
