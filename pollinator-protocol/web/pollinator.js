"use strict";
/* Pollinator Protocol demo — a labelled simulation, mirroring CONTRACT.md.
   Flowers decide on observable fields only (origin species + fitness).
   A grain's harmful flag and contaminant kind are ground truth for the
   counters; flowers cannot observe them, and the contaminant mimics
   fitness 0.95 so selective flowers wave it through. */

const SPECIES = [
  { name: "A", color: "#c2543a" },
  { name: "B", color: "#3a7ca5" },
  { name: "C", color: "#7a5aa6" },
  { name: "D", color: "#c99700" },
];
const N_FLOWERS = 48;
const N_BEES = 12;
const BEE_CAPACITY = 3;
const SELECTIVE_THRESHOLD = 0.7;
const REGISTRY_BANDWIDTH = 6; // flowers polling per registry tick
const SEED = 42;

const canvas = document.getElementById("field");
const ctx = canvas.getContext("2d");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Small deterministic RNG so every reset/policy run starts from the same field.
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

let rng, flowers, bees, grains, registry, counters, tick, pollLines;
let policy = "selective";
let contaminantOn = true;
let paused = false;
let lastSummaryAt = 0;

function buildField() {
  rng = mulberry32(SEED);
  grains = new Map();
  const addGrain = (g) => { grains.set(g.id, g); return g; };

  // Flowers clustered by species into four beds, jittered by the seeded RNG.
  const beds = [
    { x: 0.25, y: 0.28 }, { x: 0.75, y: 0.28 },
    { x: 0.25, y: 0.74 }, { x: 0.75, y: 0.74 },
  ];
  flowers = [];
  for (let i = 0; i < N_FLOWERS; i++) {
    const species = i % SPECIES.length;
    const bed = beds[species];
    const flower = {
      id: i,
      species,
      x: (bed.x + (rng() - 0.5) * 0.36) * canvas.width,
      y: (bed.y + (rng() - 0.5) * 0.34) * canvas.height,
      knowledge: new Set(),
      contaminated: false,
    };
    // Each flower starts knowing one local idea of its own species.
    const local = addGrain({
      id: "local-" + i, kind: "idea", origin: species,
      fitness: 0.35 + rng() * 0.6, harmful: false,
    });
    flower.knowledge.add(local.id);
    flowers.push(flower);
  }

  // The target beneficial idea starts at one flower.
  const target = addGrain({
    id: "target", kind: "idea", origin: flowers[0].species,
    fitness: 0.9, harmful: false,
  });
  flowers[0].knowledge.add(target.id);

  // The contaminant starts at a flower of a different species, mimicking
  // high fitness. Its harmful flag is never visible to flower decisions.
  if (contaminantOn) {
    const host = flowers.find((f) => f.species !== flowers[0].species);
    const bad = addGrain({
      id: "contaminant", kind: "contaminant", origin: host.species,
      fitness: 0.95, harmful: true,
    });
    host.knowledge.add(bad.id);
    host.contaminated = true;
  }

  bees = [];
  for (let i = 0; i < N_BEES; i++) {
    const home = flowers[Math.floor(rng() * flowers.length)];
    bees.push({
      id: i, x: home.x, y: home.y, load: [],
      target: pickFlower(home), speed: 260 + rng() * 140, // px per second
    });
  }
  // Stage the opening honestly: one bee has just visited the target's flower
  // and carries the idea; if present, another carries the contaminant.
  bees[0].x = flowers[0].x; bees[0].y = flowers[0].y;
  bees[0].load = ["target", "local-0"];
  bees[0].target = pickFlower(flowers[0]);
  if (contaminantOn) {
    const host = flowers.find((f) => f.knowledge.has("contaminant"));
    bees[1].x = host.x; bees[1].y = host.y;
    bees[1].load = ["contaminant", "local-" + host.id];
    bees[1].target = pickFlower(host);
  }

  registry = new Set();
  pollLines = [];
  counters = { cross: 0, rejections: 0, accepted: 0 };
  tick = 0;
}

function pickFlower(exclude) {
  // Bees forage locally: of three random candidates, visit the nearest.
  let best = null, bestDist = Infinity;
  for (let i = 0; i < 3; i++) {
    const f = flowers[Math.floor(rng() * flowers.length)];
    if (f === exclude) continue;
    const d = Math.hypot(f.x - exclude.x, f.y - exclude.y);
    if (d < bestDist) { best = f; bestDist = d; }
  }
  return best || flowers[0];
}

// Acceptance uses observable fields only: origin species and fitness.
// Harmfulness is unobservable by design — that is the point of the model.
function accepts(flower, grain) {
  if (policy === "open") return true;
  if (policy === "strict") return grain.origin === flower.species;
  // selective (registry mode never calls this: registry output is trusted)
  if (grain.origin === flower.species) return true;
  return grain.fitness >= SELECTIVE_THRESHOLD;
}

function receive(flower, grain, trusted) {
  if (flower.knowledge.has(grain.id)) return "known";
  if (!trusted && !accepts(flower, grain)) {
    counters.rejections++;
    return "rejected";
  }
  flower.knowledge.add(grain.id);
  counters.accepted++;
  if (grain.origin !== flower.species) counters.cross++;
  if (grain.harmful) flower.contaminated = true;
  return grain.harmful ? "contaminated" : "accepted";
}

function beeVisit(bee, flower) {
  for (const id of bee.load) receive(flower, grains.get(id), false);
  // Bees drop their load and pick up to capacity, preferring higher-fitness
  // grains (attractive pollen) — stated here so the bias is not hidden.
  const known = [...flower.knowledge].map((id) => grains.get(id));
  bee.load = [];
  while (bee.load.length < BEE_CAPACITY && known.length) {
    const total = known.reduce((s, g) => s + g.fitness, 0);
    let r = rng() * total, idx = 0;
    while (idx < known.length - 1 && (r -= known[idx].fitness) > 0) idx++;
    bee.load.push(known.splice(idx, 1)[0].id);
  }
  tick++;
}

function registryTick() {
  // Flowers poll the central registry: submit everything they know, then
  // trust whatever it distributes back. A poisoned registry therefore
  // spreads the contaminant as efficiently as the target idea.
  pollLines = [];
  for (let n = 0; n < REGISTRY_BANDWIDTH; n++) {
    const flower = flowers[Math.floor(rng() * flowers.length)];
    for (const id of flower.knowledge) registry.add(id);
    for (const id of registry) receive(flower, grains.get(id), true);
    pollLines.push(flower);
  }
  tick++;
}

function stepSimulation(dtSeconds) {
  if (policy === "registry") { registryTick(); return; }
  if (reducedMotion) {
    // No interpolated flight: each bee makes one discrete visit per step.
    for (const bee of bees) {
      bee.x = bee.target.x; bee.y = bee.target.y;
      beeVisit(bee, bee.target);
      bee.target = pickFlower(bee.target);
    }
    return;
  }
  for (const bee of bees) {
    const dx = bee.target.x - bee.x, dy = bee.target.y - bee.y;
    const dist = Math.hypot(dx, dy);
    const travel = bee.speed * dtSeconds;
    if (dist <= travel) {
      bee.x = bee.target.x; bee.y = bee.target.y;
      beeVisit(bee, bee.target);
      bee.target = pickFlower(bee.target);
    } else {
      bee.x += (dx / dist) * travel;
      bee.y += (dy / dist) * travel;
    }
  }
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  if (policy === "registry") {
    const cx = canvas.width / 2, cy = canvas.height / 2;
    ctx.strokeStyle = "rgba(76,107,47,0.45)";
    ctx.lineWidth = 1.5;
    for (const f of pollLines) {
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(f.x, f.y); ctx.stroke();
    }
    ctx.fillStyle = "#33402a";
    ctx.beginPath(); ctx.arc(cx, cy, 20, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#fffdf4";
    ctx.font = "bold 11px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("REGISTRY", cx, cy + 4);
    ctx.fillStyle = "#33402a";
    ctx.fillText(registry.size + " grains held", cx, cy + 36);
  }

  for (const f of flowers) {
    // Petals in the species colour.
    ctx.fillStyle = SPECIES[f.species].color;
    for (let p = 0; p < 5; p++) {
      const a = (p / 5) * Math.PI * 2;
      ctx.beginPath();
      ctx.arc(f.x + Math.cos(a) * 7, f.y + Math.sin(a) * 7, 5.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = f.contaminated ? "#2b2118" : "#f7e8a0";
    ctx.beginPath(); ctx.arc(f.x, f.y, 4.5, 0, Math.PI * 2); ctx.fill();
    if (f.knowledge.has("target")) {
      ctx.strokeStyle = "#4c6b2f"; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.arc(f.x, f.y, 14, 0, Math.PI * 2); ctx.stroke();
    }
  }

  if (policy !== "registry") {
    for (const bee of bees) {
      ctx.fillStyle = "#f2c230";
      ctx.beginPath(); ctx.ellipse(bee.x, bee.y, 7, 5, 0, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#2b2118"; ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(bee.x - 2, bee.y - 4); ctx.lineTo(bee.x - 2, bee.y + 4);
      ctx.moveTo(bee.x + 2, bee.y - 4); ctx.lineTo(bee.x + 2, bee.y + 4);
      ctx.stroke();
      if (bee.load.includes("contaminant")) {
        ctx.fillStyle = "#2b2118";
        ctx.beginPath(); ctx.arc(bee.x, bee.y - 8, 2.5, 0, Math.PI * 2); ctx.fill();
      }
    }
  }
}

function stats() {
  const knowing = flowers.filter((f) => f.knowledge.has("target")).length;
  const contaminated = flowers.filter((f) => f.contaminated).length;
  return {
    coverage: knowing / flowers.length,
    contamination: contaminated / flowers.length,
    knowing, contaminated,
    cross: counters.cross, rejections: counters.rejections,
    accepted: counters.accepted, tick,
  };
}

const POLICY_NOTES = {
  open: "Open policy: every grain is accepted, so the target idea and the contaminant spread at the same speed.",
  selective: "Selective policy: foreign grains need fitness ≥ 0.7. The target (0.9) passes — but so does the contaminant, which mimics fitness 0.95. Harm is not observable, so fitness alone cannot keep it out.",
  strict: "Strict policy: only own-species grains are accepted. The contaminant is contained to its home species, but the target idea can never cross species either — coverage caps at one species' share.",
  registry: "Central registry: bees are idle while flowers poll the registry and trust its output. Distribution is fast and indiscriminate — a poisoned registry spreads the contaminant everywhere it spreads the idea.",
};

function renderCounters(force) {
  const now = performance.now();
  const s = stats();
  document.getElementById("coverage").textContent = Math.round(s.coverage * 100) + "%";
  document.getElementById("contamination").textContent = Math.round(s.contamination * 100) + "%";
  document.getElementById("cross").textContent = String(s.cross);
  document.getElementById("rejections").textContent = String(s.rejections);
  document.getElementById("tick").textContent = String(s.tick);
  if (force || now - lastSummaryAt > 1000) {
    lastSummaryAt = now;
    const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");
    document.getElementById("summary").textContent =
      "Coverage is " + Math.round(s.coverage * 100) + "% (" + s.knowing + " of " +
      flowers.length + " flowers know the target idea). Contamination is " +
      Math.round(s.contamination * 100) + "% (" + plural(s.contaminated, "flower") +
      "). So far there have been " + plural(s.cross, "cross-pollination") +
      " and " + plural(s.rejections, "rejection") + ".";
  }
}

let lastFrameAt = 0;
let slowClockMs = 0;
function loop(now) {
  const dt = Math.min(0.1, (now - lastFrameAt) / 1000 || 0.016);
  lastFrameAt = now;
  if (!paused) {
    if (policy === "registry" || reducedMotion) {
      // Registry polls and reduced-motion steps run on a slower clock.
      slowClockMs += dt * 1000;
      if (slowClockMs >= 700) { slowClockMs = 0; stepSimulation(dt); }
    } else {
      stepSimulation(dt);
    }
    draw();
    renderCounters(false);
  }
  requestAnimationFrame(loop);
}

function reset() {
  buildField();
  document.getElementById("policy-note").textContent = POLICY_NOTES[policy];
  draw();
  renderCounters(true);
}

const pauseBtn = document.getElementById("pause");
function setPaused(value) {
  paused = value;
  pauseBtn.textContent = paused ? "Resume" : "Pause";
  pauseBtn.setAttribute("aria-pressed", String(paused));
}
pauseBtn.addEventListener("click", () => setPaused(!paused));
document.getElementById("step").addEventListener("click", () => {
  setPaused(true);
  if (policy === "registry" || reducedMotion) stepSimulation(0);
  else for (let i = 0; i < 30; i++) stepSimulation(1 / 30);
  draw();
  renderCounters(true);
});
document.getElementById("reset").addEventListener("click", reset);

const policyInputs = [...document.querySelectorAll('input[name="policy"]')];
for (const input of policyInputs) {
  input.addEventListener("change", () => { policy = input.value; reset(); });
}
const contaminantInput = document.getElementById("contaminant");
contaminantInput.addEventListener("change", () => {
  contaminantOn = contaminantInput.checked;
  reset();
});

document.addEventListener("keydown", (event) => {
  if (event.metaKey || event.ctrlKey || event.altKey) return;
  const key = event.key.toLowerCase();
  if (key === "p") setPaused(!paused);
  else if (key === "r") reset();
  else if (key === "c") {
    contaminantInput.checked = !contaminantInput.checked;
    contaminantOn = contaminantInput.checked;
    reset();
  } else if (["1", "2", "3", "4"].includes(key)) {
    const input = policyInputs[Number(key) - 1];
    input.checked = true;
    policy = input.value;
    reset();
  }
});

// Exposed for headless verification and screenshots; read-only snapshot.
window.__pollinator = {
  stats,
  get policy() { return policy; },
  get reducedMotion() { return reducedMotion; },
};

reset();
requestAnimationFrame(() => {
  document.getElementById("loading").hidden = true;
  loop();
});
