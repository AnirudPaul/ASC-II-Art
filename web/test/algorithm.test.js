import { describe, it, expect } from "vitest";
import { computeCellDims, cellLuminanceAndColor, sobelPerCell } from "../src/algorithm.js";

describe("computeCellDims", () => {
  it("computes cell dims for square image at W=100", () => {
    const { cellW, cellH, H } = computeCellDims(1000, 1000, 100);
    expect(cellW).toBe(10);
    expect(cellH).toBe(20);
    expect(H).toBe(50);
  });

  it("landscape image at W=120", () => {
    const { cellW, cellH, H } = computeCellDims(1920, 1080, 120);
    expect(cellW).toBe(16);
    expect(cellH).toBe(32);
    expect(H).toBe(33);
  });

  it("crops remainder pixels", () => {
    const { cellW, cellH, H } = computeCellDims(1003, 1003, 100);
    expect(cellW).toBe(10);
    expect(cellH).toBe(20);
    expect(H).toBe(50);
  });
});

describe("cellLuminanceAndColor", () => {
  it("solid white → L=255 everywhere", () => {
    const buf = new Uint8ClampedArray(4 * 4 * 4);
    for (let i = 0; i < buf.length; i += 4) {
      buf[i] = 255; buf[i + 1] = 255; buf[i + 2] = 255; buf[i + 3] = 255;
    }
    const { lum } = cellLuminanceAndColor(buf, 4, 4, 2, 2, 2, 2);
    expect(Array.from(lum)).toEqual([255, 255, 255, 255]);
  });

  it("pure red → L=76 (BT.601)", () => {
    const buf = new Uint8ClampedArray(2 * 2 * 4);
    for (let i = 0; i < buf.length; i += 4) { buf[i] = 255; buf[i + 3] = 255; }
    const { lum } = cellLuminanceAndColor(buf, 2, 2, 2, 2, 1, 1);
    expect(lum[0]).toBe(76);
  });

  it("pure green → L=149", () => {
    const buf = new Uint8ClampedArray(2 * 2 * 4);
    for (let i = 0; i < buf.length; i += 4) { buf[i + 1] = 255; buf[i + 3] = 255; }
    const { lum } = cellLuminanceAndColor(buf, 2, 2, 2, 2, 1, 1);
    expect(lum[0]).toBe(149);
  });

  it("pure blue → L=29", () => {
    const buf = new Uint8ClampedArray(2 * 2 * 4);
    for (let i = 0; i < buf.length; i += 4) { buf[i + 2] = 255; buf[i + 3] = 255; }
    const { lum } = cellLuminanceAndColor(buf, 2, 2, 2, 2, 1, 1);
    expect(lum[0]).toBe(29);
  });
});

describe("sobelPerCell", () => {
  it("solid image: no edges", () => {
    const buf = new Uint8ClampedArray(10 * 10 * 4);
    for (let i = 0; i < buf.length; i += 4) {
      buf[i] = 128; buf[i+1] = 128; buf[i+2] = 128; buf[i+3] = 255;
    }
    const { mag } = sobelPerCell(buf, 10, 10, 5, 5, 2, 2);
    for (const m of mag) expect(m).toBe(0);
  });

  it("vertical edge: high magnitude in containing cells", () => {
    const buf = new Uint8ClampedArray(10 * 10 * 4);
    for (let y = 0; y < 10; y++) {
      for (let x = 0; x < 10; x++) {
        const v = x >= 5 ? 255 : 0;
        const idx = (y * 10 + x) * 4;
        buf[idx] = v; buf[idx+1] = v; buf[idx+2] = v; buf[idx+3] = 255;
      }
    }
    const { mag } = sobelPerCell(buf, 10, 10, 5, 5, 2, 2);
    let maxMag = 0;
    for (const m of mag) if (m > maxMag) maxMag = m;
    expect(maxMag).toBeGreaterThan(100);
  });
});
