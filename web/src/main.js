import { convert } from "./algorithm.js";
import { loadTheme } from "./themes.js";
import { renderToCanvas } from "./render.js";

async function smokeRender() {
  const theme = await loadTheme("matrix");
  const w = 80, h = 40;
  const pixels = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      const v = Math.floor((x / w) * 255);
      pixels[i] = v; pixels[i+1] = v; pixels[i+2] = v; pixels[i+3] = 255;
    }
  }
  const grid = convert(pixels, w, h, theme, 20, 0.5);
  const canvas = document.createElement("canvas");
  renderToCanvas(grid, theme, canvas);
  document.getElementById("app").innerHTML = "";
  document.getElementById("app").appendChild(canvas);
}

smokeRender().catch(e => {
  document.getElementById("app").textContent = "Error: " + e.message;
});
