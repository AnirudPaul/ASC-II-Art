import { convert } from "./algorithm.js";
import { renderToCanvas, exportPNG, exportSVG } from "./render.js";
import { buildThemePicker, bindSlider } from "./ui/controls.js";

const state = {
  theme: null,
  width: 120,
  edgeSensitivity: 0.5,
  fxIntensity: 0.6,
  lastSource: null,
  lastGrid: null,
};

const canvas = document.getElementById("output-canvas");

function rerender() {
  if (!state.lastSource || !state.theme) return;
  const { pixels, w, h } = state.lastSource;
  state.lastGrid = convert(pixels, w, h, state.theme, state.width, state.edgeSensitivity);
  renderToCanvas(state.lastGrid, state.theme, canvas, state.fxIntensity);
}

(async function init() {
  const themePicker = document.getElementById("theme-picker");
  state.theme = await buildThemePicker(themePicker, (t) => {
    state.theme = t;
    rerender();
  });

  const widthInput = document.getElementById("slider-width");
  bindSlider(widthInput, document.getElementById("slider-width-val"), v => {
    state.width = v;
    rerender();
    return String(v);
  });

  const edgeInput = document.getElementById("slider-edge");
  bindSlider(edgeInput, document.getElementById("slider-edge-val"), v => {
    state.edgeSensitivity = v / 100;
    rerender();
    return state.edgeSensitivity.toFixed(2);
  });

  const fxInput = document.getElementById("slider-fx");
  bindSlider(fxInput, document.getElementById("slider-fx-val"), v => {
    state.fxIntensity = v / 100;
    rerender();
    return state.fxIntensity.toFixed(2);
  });

  document.getElementById("btn-save-png").addEventListener("click", () => {
    if (!state.lastGrid) return;
    exportPNG(canvas);
  });
  document.getElementById("btn-save-svg").addEventListener("click", () => {
    if (!state.lastGrid) return;
    exportSVG(state.lastGrid, state.theme, state.fxIntensity);
  });
})();

export { state, rerender };
