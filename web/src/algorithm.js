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
