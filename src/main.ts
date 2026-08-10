import "./style.css";

const STORAGE_KEY = "capibarago.taps";

const app = document.querySelector<HTMLDivElement>("#app");
if (!app) {
  throw new Error("Root element #app not found");
}

let taps = Number(localStorage.getItem(STORAGE_KEY) ?? 0);

app.innerHTML = `
  <div class="brand">
    <h1>capibarago</h1>
    <span class="tag">CAP × MONO</span>
  </div>
  <p class="sub">Dev environment smoke test — tap the capybara.</p>
  <div class="stage" id="stage">
    <span class="capy" id="capy" role="button" aria-label="capybara">🦫</span>
  </div>
  <div class="hud">
    <div class="score"><span id="count">${taps}</span><small>taps</small></div>
    <button class="reset" id="reset">reset</button>
  </div>
`;

const capy = document.querySelector<HTMLSpanElement>("#capy")!;
const stage = document.querySelector<HTMLDivElement>("#stage")!;
const count = document.querySelector<HTMLSpanElement>("#count")!;
const reset = document.querySelector<HTMLButtonElement>("#reset")!;

function render(): void {
  count.textContent = String(taps);
  localStorage.setItem(STORAGE_KEY, String(taps));
}

function popText(x: number, y: number): void {
  const pop = document.createElement("span");
  pop.className = "pop";
  pop.textContent = "+1";
  pop.style.left = `${x}px`;
  pop.style.top = `${y}px`;
  stage.appendChild(pop);
  window.setTimeout(() => pop.remove(), 650);
}

capy.addEventListener("click", (event) => {
  taps += 1;
  render();
  const rect = stage.getBoundingClientRect();
  popText(event.clientX - rect.left, event.clientY - rect.top);
});

reset.addEventListener("click", () => {
  taps = 0;
  render();
});

render();
