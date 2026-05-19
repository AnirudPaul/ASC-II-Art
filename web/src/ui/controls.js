import { listThemes, loadTheme } from "../themes.js";

export async function buildThemePicker(container, onChange) {
  const ids = listThemes();
  const themes = {};
  for (const id of ids) {
    themes[id] = await loadTheme(id);
  }
  container.innerHTML = "";
  let selected = ids[0];
  ids.forEach((id) => {
    const btn = document.createElement("button");
    btn.textContent = themes[id].name;
    btn.dataset.id = id;
    if (id === selected) btn.classList.add("selected");
    btn.addEventListener("click", () => {
      selected = id;
      container.querySelectorAll("button").forEach((b) =>
        b.classList.toggle("selected", b.dataset.id === id)
      );
      onChange(themes[id]);
    });
    container.appendChild(btn);
  });
  return themes[selected];
}

export function bindSlider(input, valueEl, mapper) {
  const update = () => {
    valueEl.textContent = mapper(input.valueAsNumber);
  };
  input.addEventListener("input", update);
  update();
}
