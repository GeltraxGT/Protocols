"use strict";
/* Language Evolution — in-browser simulation.
   Self-contained mirror of the Python core rules (langevo/core.py):
   invention from alphabet "abcd", learning on failure via ostensive
   feedback, shortening of unambiguous codes, inheritance with fidelity
   and mutation, dialect distance, translation via the meaning pivot.
   No network, no external resources, deterministic per seed. */

const ALPHABET = "abcd";
const COLOURS = ["red", "blue", "green", "gold", "pink", "grey"];
const SHAPES = ["circle", "square", "triangle", "star"];
const MEANINGS = [];
for (const c of COLOURS) for (const s of SHAPES) MEANINGS.push(c + "-" + s);
const AGENTS_PER = 12;
const INTERACTIONS = 600;
const TURNOVER = 0.1;
const FIDELITY = 0.9;
const SHORTEN_PROB = 0.05;

/* Deterministic PRNG (mulberry32) so a seed reproduces a run. */
function makeRng(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const pick = (rng, arr) => arr[Math.floor(rng() * arr.length)];

/* Zipf-like meaning sampling: weight 1/(rank+1). */
const WEIGHTS = MEANINGS.map((_, i) => 1 / (i + 1));
const WEIGHT_SUM = WEIGHTS.reduce((a, b) => a + b, 0);
function sampleMeaning(rng) {
  let r = rng() * WEIGHT_SUM;
  for (let i = 0; i < MEANINGS.length; i++) { r -= WEIGHTS[i]; if (r <= 0) return MEANINGS[i]; }
  return MEANINGS[MEANINGS.length - 1];
}

function inventCode(rng, existing) {
  for (let attempt = 0; attempt < 64; attempt++) {
    const len = 2 + Math.floor(rng() * 3); /* uniform 2..4 */
    let code = "";
    for (let i = 0; i < len; i++) code += ALPHABET[Math.floor(rng() * ALPHABET.length)];
    if (!existing.has(code)) return code;
  }
  return pick(rng, [...existing]); /* space effectively exhausted: allow collision */
}

function mutateCode(code, rng) {
  const ops = ["substitute", "insert", "delete"].filter(op =>
    op === "insert" ? code.length < 6 : op === "delete" ? code.length > 1 : true);
  const op = pick(rng, ops);
  const pos = Math.floor(rng() * code.length);
  const ch = ALPHABET[Math.floor(rng() * ALPHABET.length)];
  if (op === "substitute") return code.slice(0, pos) + ch + code.slice(pos + 1);
  if (op === "insert") return code.slice(0, pos) + ch + code.slice(pos);
  return code.slice(0, pos) + code.slice(pos + 1) || ch; /* never empty */
}

class Agent {
  constructor(id, community) {
    this.id = id; this.community = community;
    this.production = new Map();    /* meaning -> code */
    this.comprehension = new Map(); /* code -> meaning */
    this.successes = 0; this.attempts = 0; this.learner = false;
  }
  learn(meaning, code) {
    const old = this.production.get(meaning);
    if (old && old !== code && this.comprehension.get(old) === meaning) {
      this.comprehension.delete(old);
    }
    this.production.set(meaning, code);
    this.comprehension.set(code, meaning); /* homonymy: latest wins */
  }
  produce(meaning, rng) {
    const known = this.production.get(meaning);
    if (known) return { code: known, invented: false };
    const code = inventCode(rng, new Set(this.comprehension.keys()));
    this.learn(meaning, code);
    return { code, invented: true };
  }
  comprehend(code) { return this.comprehension.get(code) ?? null; }
}

function interact(sender, receiver, meaning, rng) {
  let { code, invented } = sender.produce(meaning, rng);
  /* Shortening: try the short form only if unambiguous for the sender. */
  if (!invented && code.length > 1 && rng() < SHORTEN_PROB) {
    const short = code.slice(0, -1);
    const holder = sender.comprehension.get(short);
    if (holder === undefined || holder === meaning) code = short;
  }
  const guessed = receiver.comprehend(code);
  const success = guessed === meaning;
  sender.attempts++; receiver.attempts++;
  if (success) { sender.successes++; receiver.successes++; sender.learn(meaning, code); }
  receiver.learn(meaning, code); /* ostensive feedback on failure; reinforcement on success */
  return { success, invented, cross: sender.community !== receiver.community };
}

function inherit(parent, childId, rng, mutationRate) {
  const child = new Agent(childId, parent.community);
  child.learner = true;
  for (const [meaning, code] of parent.production) {
    if (rng() >= FIDELITY) continue;
    child.learn(meaning, rng() < mutationRate ? mutateCode(code, rng) : code);
  }
  return child;
}

function communityLexicon(agents) {
  const counts = new Map(); /* meaning -> Map(code -> n) */
  for (const a of agents) for (const [m, c] of a.production) {
    if (!counts.has(m)) counts.set(m, new Map());
    counts.get(m).set(c, (counts.get(m).get(c) || 0) + 1);
  }
  const lex = new Map();
  for (const [m, byCode] of counts) {
    /* majority code, ties broken lexicographically for determinism */
    lex.set(m, [...byCode.entries()].sort((x, y) => y[1] - x[1] || (x[0] < y[0] ? -1 : 1))[0][0]);
  }
  return lex;
}

function lexiconDistance(a, b) {
  const meanings = new Set([...a.keys(), ...b.keys()]);
  if (meanings.size === 0) return 0;
  let differ = 0;
  for (const m of meanings) if (a.get(m) !== b.get(m)) differ++;
  return differ / meanings.size;
}

/* Translate via the meaning pivot: code -> meaning -> other dialect's code. */
function translate(code, source, target) {
  const meanings = [...source.entries()].filter(([, c]) => c === code).map(([m]) => m).sort();
  if (!meanings.length) return null;
  return target.get(meanings[0]) ?? null;
}
function translationSuccess(lexA, lexB) {
  let ok = 0, total = 0;
  for (const [meaning, code] of lexA) {
    total++;
    const other = translate(code, lexA, lexB);
    if (other !== null && translate(other, lexB, lexA) === code &&
        [...lexB.entries()].some(([m, c]) => m === meaning && c === other)) ok++;
  }
  return total ? ok / total : 0;
}

/* ---- simulation state ---- */
const $ = id => document.getElementById(id);
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let rng, communities, generation, history, timer = null, nextId = 0;

function reset() {
  stop();
  rng = makeRng(Number($("seed").value) || 0);
  communities = ["A", "B"].map(name =>
    Array.from({ length: AGENTS_PER }, () => new Agent(name + (nextId++), name)));
  generation = 0; history = [];
  render(null);
  setStatus("Reset with seed " + $("seed").value + ". No codes invented yet — " +
    "press Play or Step to run generation 1.");
}

function stepGeneration() {
  const crossRate = Number($("cross").value) / 100;
  const mutationRate = Number($("mutation").value) / 100;
  let withinOk = 0, withinN = 0, crossOk = 0, crossN = 0, invented = 0;
  for (let i = 0; i < INTERACTIONS; i++) {
    const cross = rng() < crossRate;
    const home = rng() < 0.5 ? 0 : 1;
    const sender = pick(rng, communities[home]);
    let receiver = pick(rng, communities[cross ? 1 - home : home]);
    if (receiver === sender) receiver = communities[home][(communities[home].indexOf(sender) + 1) % AGENTS_PER];
    const r = interact(sender, receiver, sampleMeaning(rng), rng);
    if (r.invented) invented++;
    if (r.cross) { crossN++; if (r.success) crossOk++; }
    else { withinN++; if (r.success) withinOk++; }
  }
  /* Turnover: a fraction of each community is replaced by learners. */
  for (const agents of communities) {
    const replaced = Math.max(1, Math.round(agents.length * TURNOVER));
    for (let i = 0; i < replaced; i++) {
      const idx = Math.floor(rng() * agents.length);
      agents[idx] = inherit(pick(rng, agents), agents[idx].community + (nextId++), rng, mutationRate);
    }
    for (const a of agents) if (generation > 0) a.learner = a.learner && a.attempts === 0;
  }
  generation++;
  const lexA = communityLexicon(communities[0]);
  const lexB = communityLexicon(communities[1]);
  const all = communities.flat();
  let lenSum = 0, lenN = 0;
  for (const a of all) for (const code of a.production.values()) { lenSum += code.length; lenN++; }
  const row = {
    generation,
    success: withinN ? withinOk / withinN : 0,
    crossSuccess: crossN ? crossOk / crossN : null,
    distance: lexiconDistance(lexA, lexB),
    meanLength: lenN ? lenSum / lenN : 0,
    coverage: lenN / (all.length * MEANINGS.length),
    translation: translationSuccess(lexA, lexB),
    invented,
  };
  history.push(row);
  render(row, lexA, lexB);
  return row;
}

/* ---- rendering: every number also stated in words ---- */
const pct = x => x === null ? "no attempts yet" : Math.round(x * 100) + "%";
function setStatus(text) { $("status").textContent = text; }

function render(row, lexA, lexB) {
  lexA = lexA || communityLexicon(communities[0]);
  lexB = lexB || communityLexicon(communities[1]);
  $("r-gen").textContent = generation;
  $("r-success").textContent = row ? pct(row.success) : "—";
  $("r-cross").textContent = row ? pct(row.crossSuccess) : "—";
  $("r-distance").textContent = row ? row.distance.toFixed(2) : "—";
  $("r-length").textContent = row ? row.meanLength.toFixed(2) + " letters" : "—";
  $("r-coverage").textContent = row ? pct(row.coverage) : "—";
  $("r-translate").textContent = row ? pct(row.translation) : "—";

  for (const [i, name] of ["a", "b"].entries()) {
    $("agents-" + name).innerHTML = communities[i].map(a =>
      `<span class="agent ${name}${a.learner ? " learner" : ""}" title="Agent ${a.id}: knows ${a.production.size} of ${MEANINGS.length} meanings${a.learner ? " (new learner, dashed ring)" : ""}">${a.production.size}</span>`
    ).join("");
    const lex = i === 0 ? lexA : lexB, other = i === 0 ? lexB : lexA;
    $("lex-" + name).querySelector("tbody").innerHTML = MEANINGS.slice(0, 8).map(m => {
      const code = lex.get(m);
      const differs = code && other.get(m) && other.get(m) !== code;
      return `<tr${differs ? ' class="diff"' : ""}><td>${m}</td>` +
        `<td class="code">${code || "— not invented yet"}</td></tr>`;
    }).join("");
  }
  const shared = MEANINGS.filter(m => lexA.get(m) && lexA.get(m) === lexB.get(m)).length;
  $("dialect-note").textContent = generation === 0
    ? "Dialects: nothing invented yet, so there is nothing to compare."
    : `Dialects: the two communities share the majority code for ${shared} of ` +
      `${MEANINGS.length} meanings. Orange codes in the tables differ between ` +
      `communities — the word “differ” is what the colour means.`;
  drawChart();
  if (row) {
    setStatus(`Generation ${row.generation}: communication succeeded ${pct(row.success)} ` +
      `within communities and ${pct(row.crossSuccess)} across them. Dialect distance ` +
      `${row.distance.toFixed(2)} (${row.distance < 0.2 ? "dialects nearly identical" :
        row.distance < 0.6 ? "dialects partly diverged" : "dialects strongly diverged"}). ` +
      `${row.invented} new codes invented this generation. Translation through the ` +
      `meaning pivot round-trips for ${pct(row.translation)} of Community A codes.`);
  }
}

function drawChart() {
  const canvas = $("chart"), ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height, pad = 34;
  ctx.clearRect(0, 0, W, H);
  ctx.strokeStyle = "#ddd5c3"; ctx.fillStyle = "#5b665f"; ctx.font = "12px system-ui";
  for (const y of [0, 0.5, 1]) {
    const yy = H - pad - y * (H - 2 * pad);
    ctx.beginPath(); ctx.moveTo(pad, yy); ctx.lineTo(W - 10, yy); ctx.stroke();
    ctx.fillText(y.toFixed(1), 6, yy + 4);
  }
  ctx.fillText("generation →", W - 110, H - 8);
  if (history.length < 2) {
    ctx.fillText(history.length ? "One generation so far — step again to draw the lines."
                                 : "No generations yet — press Play or Step.", pad + 8, H / 2);
    return;
  }
  const x = i => pad + (i / (history.length - 1)) * (W - pad - 14);
  const y = v => H - pad - v * (H - 2 * pad);
  const line = (get, colour) => {
    ctx.strokeStyle = colour; ctx.lineWidth = 2.5; ctx.beginPath();
    history.forEach((r, i) => i ? ctx.lineTo(x(i), y(get(r))) : ctx.moveTo(x(i), y(get(r))));
    ctx.stroke(); ctx.lineWidth = 1;
  };
  line(r => r.success, "#14532d");
  line(r => r.distance, "#b45309");
}

/* ---- controls ---- */
function play() {
  if (timer) return stop();
  $("play").textContent = "⏸ Pause";
  $("play").setAttribute("aria-pressed", "true");
  timer = setInterval(stepGeneration, reducedMotion ? 900 : 450);
}
function stop() {
  if (timer) clearInterval(timer);
  timer = null;
  $("play").textContent = "▶ Play";
  $("play").setAttribute("aria-pressed", "false");
}
$("play").addEventListener("click", play);
$("step").addEventListener("click", () => { stop(); stepGeneration(); });
$("reset").addEventListener("click", reset);
$("seed").addEventListener("change", reset);
$("cross").addEventListener("input", e =>
  $("cross-val").textContent = e.target.value + "% of interactions cross communities");
$("mutation").addEventListener("input", e =>
  $("mutation-val").textContent = e.target.value + "% of inherited codes mutate");
document.addEventListener("keydown", e => {
  if (e.target.matches("input, textarea, select") || e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key.toLowerCase();
  if (k === "p") play();
  else if (k === "s") { stop(); stepGeneration(); }
  else if (k === "r") reset();
});

/* Loading state -> ready. Never auto-plays, so reduced-motion and
   keyboard users start from a still, described state. */
reset();
$("loading").hidden = true;
$("app").hidden = false;
if (reducedMotion) {
  setStatus("Ready. Reduced motion is on, so nothing animates or auto-plays; " +
    "use Step one generation (or the S key) to advance at your own pace.");
}
