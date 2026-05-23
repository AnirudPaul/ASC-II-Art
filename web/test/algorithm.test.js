import { describe, it, expect } from "vitest";
import { computeCellDims, cellLuminanceAndColor, sobelPerCell, pickChar, pickColor, convert, circularMeanAngleDeg, rgbToLab } from "../src/algorithm.js";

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

describe("pickChar", () => {
  const ramp = " .:#@";
  const edges = { "0": "-", "45": "/", "90": "|", "135": "\\" };

  it("non-edge dark → sparsest", () => { expect(pickChar(0, false, 0, ramp, edges)).toBe(" "); });
  it("non-edge bright → densest", () => { expect(pickChar(255, false, 0, ramp, edges)).toBe("@"); });
  it("non-edge mid → middle", () => { expect(pickChar(128, false, 0, ramp, edges)).toBe(":"); });
  it("edge 10° → 0 bucket", () => { expect(pickChar(200, true, 10, ramp, edges)).toBe("-"); });
  it("edge 50° → 45 bucket", () => { expect(pickChar(200, true, 50, ramp, edges)).toBe("/"); });
  it("edge 85° → 90 bucket", () => { expect(pickChar(200, true, 85, ramp, edges)).toBe("|"); });
  it("edge 120° → 135 bucket", () => { expect(pickChar(200, true, 120, ramp, edges)).toBe("\\"); });
  it("edge 170° wraps to 0 bucket", () => { expect(pickChar(200, true, 170, ramp, edges)).toBe("-"); });
});

describe("pickColor", () => {
  it("monochrome returns foreground", () => {
    expect(pickColor([50, 50, 50], "monochrome", "#00ff41", null)).toBe("#00ff41");
  });
  it("palette snaps to nearest", () => {
    const palette = ["#ff0000", "#00ff00", "#0000ff"];
    expect(pickColor([200, 30, 30], "palette", "#fff", palette)).toBe("#ff0000");
  });
});

describe("convert", () => {
  it("solid white returns grid with densest char everywhere", () => {
    const theme = {
      charset: { ramp: " .:#@", edges: { "0": "-", "45": "/", "90": "|", "135": "\\" } },
      color: { mode: "monochrome", foreground: "#00ff41", palette: null },
    };
    const buf = new Uint8ClampedArray(40 * 40 * 4);
    for (let i = 0; i < buf.length; i += 4) {
      buf[i] = 255; buf[i+1] = 255; buf[i+2] = 255; buf[i+3] = 255;
    }
    const grid = convert(buf, 40, 40, theme, 4, 0);
    expect(grid.length).toBe(2);
    expect(grid[0].length).toBe(4);
    expect(grid[0][0].char).toBe("@");
  });
});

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
