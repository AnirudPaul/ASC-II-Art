import { describe, it, expect } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve, basename } from "node:path";
import { PNG } from "pngjs";
import sharp from "sharp";
import { convert } from "../src/algorithm.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(__dirname, "../..");
const SAMPLES = resolve(REPO, "samples");
const THEMES = resolve(REPO, "themes");

async function loadImagePixels(filePath) {
  const ext = filePath.toLowerCase();
  if (ext.endsWith(".png")) {
    const buf = readFileSync(filePath);
    const png = PNG.sync.read(buf);
    return { pixels: png.data, w: png.width, h: png.height };
  }
  if (ext.endsWith(".jpg") || ext.endsWith(".jpeg")) {
    // Use sharp (libjpeg-turbo) to match Pillow's JPEG decoding exactly.
    const { data, info } = await sharp(filePath).raw().toBuffer({ resolveWithObject: true });
    const { width: w, height: h, channels } = info;
    const pixels = new Uint8Array(w * h * 4);
    for (let i = 0; i < w * h; i++) {
      pixels[i * 4] = data[i * channels];
      pixels[i * 4 + 1] = data[i * channels + 1];
      pixels[i * 4 + 2] = data[i * channels + 2];
      pixels[i * 4 + 3] = 255;
    }
    return { pixels, w, h };
  }
  throw new Error(`Unsupported image: ${filePath}`);
}

function collectCases() {
  const cases = [];
  for (const theme of readdirSync(resolve(SAMPLES, "expected"))) {
    const dir = resolve(SAMPLES, "expected", theme);
    for (const f of readdirSync(dir)) {
      if (f.endsWith(".grid.json")) {
        cases.push({ theme, file: resolve(dir, f) });
      }
    }
  }
  return cases;
}

describe("JS parity with Python baseline", () => {
  for (const c of collectCases()) {
    it(`${c.theme} / ${basename(c.file)}`, async () => {
      const expected = JSON.parse(readFileSync(c.file, "utf-8"));
      const theme = JSON.parse(
        readFileSync(resolve(THEMES, `${c.theme}.json`), "utf-8")
      );
      const imgPath = resolve(SAMPLES, "input", expected.source);
      const { pixels, w, h } = await loadImagePixels(imgPath);
      const grid = convert(
        pixels, w, h, theme, expected.width, expected.edge_sensitivity
      );
      expect(grid).toEqual(expected.grid);
    });
  }
});
