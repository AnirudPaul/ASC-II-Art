import { convert } from "./algorithm.js";
import { renderToCanvas, exportPNG, exportSVG } from "./render.js";
import { buildThemePicker, bindSlider } from "./ui/controls.js";
import { openCamera, stopCamera, captureFrame } from "./camera.js";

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
  try {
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

  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  const stage = document.getElementById("stage");
  const btnUpload = document.getElementById("btn-upload");

  async function handleFile(file) {
    if (!file) return;
    const url = URL.createObjectURL(file);
    const img = new Image();
    await new Promise((res, rej) => {
      img.onload = res;
      img.onerror = rej;
      img.src = url;
    });
    const off = document.createElement("canvas");
    off.width = img.naturalWidth;
    off.height = img.naturalHeight;
    const octx = off.getContext("2d");
    octx.drawImage(img, 0, 0);
    const data = octx.getImageData(0, 0, off.width, off.height);
    state.lastSource = { pixels: data.data, w: off.width, h: off.height };
    URL.revokeObjectURL(url);
    dropzone.hidden = true;
    rerender();
  }

  fileInput.addEventListener("change", (e) => {
    handleFile(e.target.files?.[0]);
    e.target.value = "";
  });
  btnUpload.addEventListener("click", () => {
    if (mode !== "upload") setMode("upload");
    fileInput.click();
  });
  stage.addEventListener("dragover", (e) => {
    if (mode !== "upload") return;
    e.preventDefault();
    stage.classList.add("drag-over");
  });
  stage.addEventListener("dragleave", (e) => {
    if (e.target === stage) stage.classList.remove("drag-over");
  });
  stage.addEventListener("drop", (e) => {
    if (mode !== "upload") return;
    e.preventDefault();
    stage.classList.remove("drag-over");
    handleFile(e.dataTransfer.files?.[0]);
  });

  document.getElementById("btn-save-png").addEventListener("click", () => {
    if (!state.lastGrid) return;
    exportPNG(canvas);
  });
  document.getElementById("btn-save-svg").addEventListener("click", () => {
    if (!state.lastGrid) return;
    exportSVG(state.lastGrid, state.theme, state.fxIntensity);
  });

  const modeUpload = document.getElementById("mode-upload");
  const modeCam = document.getElementById("mode-cam");
  const camVideo = document.getElementById("cam-video");
  const snapshotBtn = document.getElementById("btn-snapshot");
  let mode = "upload";
  let camStream = null;
  let camRAF = null;

  function setMode(newMode) {
    mode = newMode;
    modeUpload.classList.toggle("active", mode === "upload");
    modeCam.classList.toggle("active", mode === "cam");
    snapshotBtn.hidden = mode !== "cam";

    if (mode === "upload") {
      stopCam();
      dropzone.hidden = !!state.lastSource;
    } else {
      dropzone.hidden = true;
      startCam();
    }
  }

  async function startCam() {
    try {
      camStream = await openCamera(camVideo);
      loopCam();
    } catch (e) {
      dropzone.hidden = false;
      dropzone.textContent = "Camera denied or unavailable. Upload an image instead.";
      setMode("upload");
    }
  }

  function stopCam() {
    stopCamera(camStream);
    camStream = null;
    if (camRAF) {
      cancelAnimationFrame(camRAF);
      camRAF = null;
    }
  }

  function loopCam() {
    if (!camStream) return;
    state.lastSource = captureFrame(camVideo);
    const liveW = Math.min(state.width, 120);
    state.lastGrid = convert(
      state.lastSource.pixels, state.lastSource.w, state.lastSource.h,
      state.theme, liveW, state.edgeSensitivity
    );
    renderToCanvas(state.lastGrid, state.theme, canvas, state.fxIntensity);
    camRAF = requestAnimationFrame(loopCam);
  }

  modeUpload.addEventListener("click", () => setMode("upload"));
  modeCam.addEventListener("click", () => setMode("cam"));

  snapshotBtn.addEventListener("click", () => {
    if (!state.lastSource) return;
    state.lastGrid = convert(
      state.lastSource.pixels, state.lastSource.w, state.lastSource.h,
      state.theme, state.width, state.edgeSensitivity
    );
    renderToCanvas(state.lastGrid, state.theme, canvas, state.fxIntensity);
  });

  if (!state.lastSource) {
    const w = 600, h = 400;
    const pixels = new Uint8ClampedArray(w * h * 4);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        const dx = x - w * 0.5;
        const dy = y - h * 0.45;
        const v = Math.min(255, Math.floor((x + y) / (w + h) * 255 * 1.4));
        const inCircle = dx * dx + dy * dy < 120 * 120;
        const vv = inCircle ? Math.min(255, v + 80) : v;
        pixels[i] = vv; pixels[i+1] = vv; pixels[i+2] = vv; pixels[i+3] = 255;
      }
    }
    state.lastSource = { pixels, w, h };
    dropzone.hidden = true;
    rerender();
  }
  } catch (e) {
    document.body.innerHTML = `<div style="padding:32px;color:#f55;font-family:monospace">
      Failed to initialize: ${e.message}
    </div>`;
  }
})();

export { state, rerender };
