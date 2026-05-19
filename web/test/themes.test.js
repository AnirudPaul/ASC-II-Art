import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { validateTheme } from "../src/themes.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const themesDir = resolve(__dirname, "../../themes");

describe("validateTheme", () => {
  it("matrix theme is valid", () => {
    const t = JSON.parse(readFileSync(resolve(themesDir, "matrix.json"), "utf-8"));
    expect(() => validateTheme(t)).not.toThrow();
  });

  it("cyberpunk theme is valid", () => {
    const t = JSON.parse(readFileSync(resolve(themesDir, "cyberpunk.json"), "utf-8"));
    expect(() => validateTheme(t)).not.toThrow();
  });

  it("rejects missing required fields", () => {
    expect(() => validateTheme({ id: "x" })).toThrow();
  });

  it("rejects palette mode without palette", () => {
    expect(() => validateTheme({
      id: "x", name: "x", description: "",
      charset: { ramp: "abcd", edges: { "0": "-", "45": "/", "90": "|", "135": "\\" } },
      color: { mode: "palette", background: "#000", foreground: "#fff", palette: null },
      postfx: {}, frame: {},
    })).toThrow(/palette/);
  });
});
