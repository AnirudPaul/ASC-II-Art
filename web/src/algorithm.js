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
      let maxMag = 0, maxAng = 0;
      for (let py = 0; py < cellH; py++) {
        const srcY = cy * cellH + py;
        for (let px = 0; px < cellW; px++) {
          const srcX = cx * cellW + px;
          const i = srcY * sourceW + srcX;
          const m = Math.sqrt(gx[i] * gx[i] + gy[i] * gy[i]);
          if (m > maxMag) {
            maxMag = m;
            let a = (Math.atan2(gy[i], gx[i]) * 180) / Math.PI;
            a = ((a % 180) + 180) % 180;
            maxAng = a;
          }
        }
      }
      const ci = cy * W + cx;
      mag[ci] = maxMag;
      angle[ci] = maxAng;
    }
  }
  return { mag, angle };
}
