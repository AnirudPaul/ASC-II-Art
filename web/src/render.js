import { CELL_W_PX, CELL_H_PX } from "./ui/canvas.js";

const FONT_FAMILY = "'JetBrains Mono', 'Courier New', monospace";
const FONT_SIZE = CELL_H_PX - 4;

export function renderToCanvas(grid, theme, canvas, fxIntensity = 0.6) {
  const rows = grid.length;
  const cols = rows ? grid[0].length : 0;
  canvas.width = cols * CELL_W_PX;
  canvas.height = rows * CELL_H_PX;
  const ctx = canvas.getContext("2d");

  ctx.fillStyle = theme.color.background;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.font = `${FONT_SIZE}px ${FONT_FAMILY}`;
  ctx.textBaseline = "top";
  for (let y = 0; y < rows; y++) {
    const row = grid[y];
    for (let x = 0; x < cols; x++) {
      const cell = row[x];
      if (cell.char === " ") continue;
      ctx.fillStyle = cell.color;
      ctx.fillText(cell.char, x * CELL_W_PX, y * CELL_H_PX);
    }
  }

  applyPostFX(ctx, canvas, theme, fxIntensity);
}

function applyPostFX(ctx, canvas, theme, fxIntensity) {
  const postfx = theme.postfx || {};
  const W = canvas.width;
  const H = canvas.height;

  const textData = ctx.getImageData(0, 0, W, H);

  if (postfx.glow?.enabled && fxIntensity > 0) {
    const radius = postfx.glow.radius * fxIntensity;
    if (radius > 0) {
      const off = document.createElement("canvas");
      off.width = W; off.height = H;
      const octx = off.getContext("2d");
      octx.putImageData(textData, 0, 0);

      ctx.save();
      ctx.filter = `blur(${radius}px)`;
      ctx.globalCompositeOperation = "lighter";
      ctx.globalAlpha = Math.min(1, postfx.glow.intensity * fxIntensity) * 0.7;
      ctx.drawImage(off, 0, 0);
      ctx.restore();
    }
  }

  if (postfx.scanlines?.enabled && fxIntensity > 0) {
    const opacity = postfx.scanlines.opacity * fxIntensity;
    const spacing = Math.max(2, postfx.scanlines.spacing | 0);
    ctx.save();
    ctx.fillStyle = `rgba(0,0,0,${opacity})`;
    for (let y = 0; y < H; y += spacing) {
      ctx.fillRect(0, y, W, 1);
    }
    ctx.restore();
  }

  if (postfx.chromatic_aberration?.enabled && fxIntensity > 0) {
    const offset = Math.max(1, Math.round(
      postfx.chromatic_aberration.offset_px * fxIntensity
    ));
    const snapshot = ctx.getImageData(0, 0, W, H);
    const out = ctx.createImageData(W, H);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const di = (y * W + x) * 4;
        const xR = Math.max(0, x - offset);
        const xB = Math.min(W - 1, x + offset);
        out.data[di] = snapshot.data[(y * W + xR) * 4];
        out.data[di + 1] = snapshot.data[(y * W + x) * 4 + 1];
        out.data[di + 2] = snapshot.data[(y * W + xB) * 4 + 2];
        out.data[di + 3] = 255;
      }
    }
    ctx.putImageData(out, 0, 0);
  }

  if (postfx.vignette?.enabled && fxIntensity > 0) {
    const intensity = postfx.vignette.intensity * fxIntensity;
    const cx = W / 2, cy = H / 2;
    const maxR = Math.sqrt(cx * cx + cy * cy);
    const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, maxR);
    grad.addColorStop(0, "rgba(0,0,0,0)");
    grad.addColorStop(1, `rgba(0,0,0,${intensity})`);
    ctx.save();
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
  }

  if (postfx.grain?.enabled && fxIntensity > 0) {
    const intensity = postfx.grain.intensity * fxIntensity;
    const data = ctx.getImageData(0, 0, W, H);
    for (let i = 0; i < data.data.length; i += 4) {
      const n = (Math.random() - 0.5) * 60 * intensity;
      data.data[i] = Math.max(0, Math.min(255, data.data[i] + n));
      data.data[i+1] = Math.max(0, Math.min(255, data.data[i+1] + n));
      data.data[i+2] = Math.max(0, Math.min(255, data.data[i+2] + n));
    }
    ctx.putImageData(data, 0, 0);
  }
}

export function exportPNG(canvas, filename = "asc-art.png") {
  canvas.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, "image/png");
}

export function buildSVG(grid, theme, fxIntensity = 0.6) {
  const rows = grid.length;
  const cols = rows ? grid[0].length : 0;
  const W = cols * CELL_W_PX;
  const H = rows * CELL_H_PX;
  const bg = theme.color.background;
  const postfx = theme.postfx || {};

  const parts = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" ` +
      `viewBox="0 0 ${W} ${H}">`,
    `<rect width="100%" height="100%" fill="${bg}"/>`,
  ];

  const glowEnabled = postfx.glow?.enabled && fxIntensity > 0;
  if (glowEnabled) {
    const r = postfx.glow.radius * fxIntensity;
    parts.push(
      `<defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%">` +
      `<feGaussianBlur stdDeviation="${r}" result="b"/>` +
      `<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>` +
      `</filter></defs>`
    );
  }
  const groupAttr = glowEnabled ? ' filter="url(#glow)"' : "";
  parts.push(
    `<g font-family="JetBrains Mono, monospace" font-size="${CELL_H_PX - 4}" ` +
    `dominant-baseline="hanging"${groupAttr}>`
  );

  const xmlEscape = (s) =>
    s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const cell = grid[y][x];
      if (cell.char === " ") continue;
      parts.push(
        `<text x="${x * CELL_W_PX}" y="${y * CELL_H_PX}" fill="${cell.color}">` +
        `${xmlEscape(cell.char)}</text>`
      );
    }
  }
  parts.push("</g>");

  if (postfx.scanlines?.enabled && fxIntensity > 0) {
    const op = postfx.scanlines.opacity * fxIntensity;
    const sp = Math.max(2, postfx.scanlines.spacing | 0);
    parts.push(
      `<defs><pattern id="scan" width="1" height="${sp}" patternUnits="userSpaceOnUse">` +
      `<rect width="1" height="1" fill="black" opacity="${op}"/></pattern></defs>` +
      `<rect width="100%" height="100%" fill="url(#scan)"/>`
    );
  }

  parts.push("</svg>");
  return parts.join("\n");
}

export function exportSVG(grid, theme, fxIntensity = 0.6, filename = "asc-art.svg") {
  const svg = buildSVG(grid, theme, fxIntensity);
  const blob = new Blob([svg], { type: "image/svg+xml" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
