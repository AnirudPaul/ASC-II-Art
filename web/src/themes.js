// Theme loading + validation for the web app.
// At runtime, themes are fetched from /matrix.json, /cyberpunk.json via vite's publicDir.

export function validateTheme(theme) {
  const required = ["id", "name", "description", "charset", "color", "postfx", "frame"];
  for (const k of required) {
    if (!(k in theme)) throw new Error(`Theme missing field: ${k}`);
  }
  if (!theme.charset.ramp || theme.charset.ramp.length < 4) {
    throw new Error("charset.ramp must have length >= 4");
  }
  const edgeKeys = Object.keys(theme.charset.edges || {}).sort();
  if (edgeKeys.join(",") !== "0,135,45,90") {
    throw new Error("charset.edges must have exactly keys 0, 45, 90, 135");
  }
  if (!["monochrome", "palette"].includes(theme.color.mode)) {
    throw new Error("color.mode must be 'monochrome' or 'palette'");
  }
  if (theme.color.mode === "palette" &&
      (!theme.color.palette || theme.color.palette.length === 0)) {
    throw new Error("color.palette is required when mode is 'palette'");
  }
}

const THEME_IDS = ["matrix", "cyberpunk"];

export async function loadTheme(id) {
  if (!THEME_IDS.includes(id)) {
    throw new Error(`Unknown theme '${id}'. Available: ${THEME_IDS.join(", ")}`);
  }
  const res = await fetch(`./${id}.json`);
  if (!res.ok) throw new Error(`Failed to fetch theme ${id}: ${res.status}`);
  const theme = await res.json();
  validateTheme(theme);
  return theme;
}

export function listThemes() {
  return [...THEME_IDS];
}
