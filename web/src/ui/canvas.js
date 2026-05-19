export const CELL_W_PX = 12;
export const CELL_H_PX = 24;

export function makeOutputCanvas(cols, rows) {
  const c = document.createElement("canvas");
  c.width = cols * CELL_W_PX;
  c.height = rows * CELL_H_PX;
  return c;
}

export function fitOutputCanvasInto(parent, canvas) {
  parent.innerHTML = "";
  canvas.style.maxWidth = "100%";
  canvas.style.height = "auto";
  parent.appendChild(canvas);
}
