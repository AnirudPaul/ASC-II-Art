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
  // Filled in Task 33
}
