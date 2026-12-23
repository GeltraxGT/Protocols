"use strict";
/* Abacus Protocol — Slice C web demo.
   In-browser simulation only: soroban bead arithmetic vs an invisible
   register-machine model. No network, no external resources. */

const RODS = 7;
const MAX = 9999999; // 10^7 - 1
const PLACES = ["millions", "hundred-thousands", "ten-thousands", "thousands",
                "hundreds", "tens", "ones"];

/* State: per rod {heaven:0|1, earth:0..4, extra:boolean}.
   `extra` is the injected impossible fifth earth bead.
   `expected` is the ledger value the operator believes is on the board;
   slips move beads without touching it. */
let rods = freshRods();
let expected = 0;
let totalBeadMoves = 0;
let busy = false;
let slipInfo = null;

function freshRods() {
  return Array.from({ length: RODS }, () => ({ heaven: 0, earth: 0, extra: false }));
}
function rodDigit(r) { return r.heaven * 5 + r.earth + (r.extra ? 1 : 0); }
function shownValue() {
  return rods.reduce((acc, r) => acc * 10 + rodDigit(r), 0);
}
function digitsOf(n) {
  const d = [];
  for (let i = 0; i < RODS; i++) { d.unshift(n % 10); n = Math.floor(n / 10); }
  return d;
}
function rodForDigit(d) {
  return { heaven: d >= 5 ? 1 : 0, earth: d % 5, extra: false };
}

/* ---- number to words (counters are reported in words) ---- */
const ONES = ["zero","one","two","three","four","five","six","seven","eight",
  "nine","ten","eleven","twelve","thirteen","fourteen","fifteen","sixteen",
  "seventeen","eighteen","nineteen"];
const TENS = ["","","twenty","thirty","forty","fifty","sixty","seventy","eighty","ninety"];
function under1000(n) {
  const parts = [];
  if (n >= 100) { parts.push(ONES[Math.floor(n / 100)] + " hundred"); n %= 100; }
  if (n >= 20) {
    parts.push(TENS[Math.floor(n / 10)] + (n % 10 ? "-" + ONES[n % 10] : ""));
  } else if (n > 0) { parts.push(ONES[n]); }
  return parts.join(" ");
}
function words(n) {
  if (n === 0) return "zero";
  const parts = [];
  const millions = Math.floor(n / 1000000);
  const thousands = Math.floor((n % 1000000) / 1000);
  const rest = n % 1000;
  if (millions) parts.push(under1000(millions) + " million");
  if (thousands) parts.push(under1000(thousands) + " thousand");
  if (rest) parts.push(under1000(rest));
  return parts.join(" ");
}
function wordsWithNumeral(n) { return words(n) + " (" + n.toLocaleString("en-US") + ")"; }

/* ---- DOM ---- */
const $ = (id) => document.getElementById(id);
const rodsEl = $("rods");
const rodEls = [];

function buildBoard() {
  for (let i = 0; i < RODS; i++) {
    const rod = document.createElement("button");
    rod.type = "button";
    rod.className = "rod";
    rod.dataset.index = String(i);
    rod.setAttribute("aria-label",
      PLACES[i] + " rod, digit 0. Arrow up adds one, arrow down subtracts one.");
    const beam = document.createElement("span");
    beam.className = "beam";
    rod.appendChild(beam);
    // heaven bead + four earth beads + one hidden extra (slip) bead
    const beads = [];
    for (let b = 0; b < 6; b++) {
      const bead = document.createElement("span");
      bead.className = "bead" + (b === 0 ? " heaven" : "") + (b === 5 ? " slipped" : "");
      bead.setAttribute("aria-hidden", "true");
      if (b === 5) bead.style.display = "none";
      rod.appendChild(bead);
      beads.push(bead);
    }
    const digit = document.createElement("span");
    digit.className = "digit";
    digit.textContent = "0";
    rod.appendChild(digit);
    rod.addEventListener("click", (ev) => manualRod(i, ev.shiftKey ? -1 : 1));
    rod.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowUp") { ev.preventDefault(); manualRod(i, 1); }
      if (ev.key === "ArrowDown") { ev.preventDefault(); manualRod(i, -1); }
    });
    rodsEl.appendChild(rod);
    rodEls.push({ rod, beads, digit });
  }
}

/* Bead resting slots (top px). Heaven bead: away at 18, touching beam at 58.
   Earth beads stack downward from the beam when active (top 114, 150, ...),
   and rest at the bottom when inactive. Active earth beads are the topmost
   `earth` of the four. */
function render() {
  rods.forEach((r, i) => {
    const { rod, beads, digit } = rodEls[i];
    beads[0].style.transform = "translateY(" + (r.heaven ? 58 : 18) + "px)";
    for (let b = 0; b < 4; b++) {
      const active = b < r.earth;
      const y = active ? 114 + b * 36 : 262 - (3 - b) * 36;
      beads[1 + b].style.transform = "translateY(" + y + "px)";
    }
    const extra = beads[5];
    extra.style.display = r.extra ? "block" : "none";
    if (r.extra) {
      extra.style.transform =
        "translateY(" + (114 + r.earth * 36) + "px) translateX(10px) rotate(-8deg)";
    }
    const d = rodDigit(r);
    digit.textContent = String(d);
    digit.style.color = d > 9 || r.extra ? "#ffb3ab" : "#fff8ea";
    rod.setAttribute("aria-label",
      PLACES[i] + " rod, digit " + d +
      (r.extra ? ", with an impossible fifth earth bead" : "") +
      ". Arrow up adds one, arrow down subtracts one.");
  });
  $("shown-value").textContent = shownValue().toLocaleString("en-US");
  $("expected-value").textContent = expected.toLocaleString("en-US");
  $("value-words").textContent = "— " + words(shownValue());
  $("c-reg-value").textContent = wordsWithNumeral(expected);
}

function log(msg) {
  const li = document.createElement("li");
  li.textContent = msg;
  const list = $("log");
  list.prepend(li);
  while (list.children.length > 40) list.removeChild(list.lastChild);
}
function announce(msg) { $("sr-status").textContent = msg; }

function reducedMotion() {
  return document.body.classList.contains("reduced-motion") ||
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
function wait(ms) {
  return new Promise((res) => setTimeout(res, reducedMotion() ? 0 : ms));
}

/* Move-count between two rod states: beads that change side of the beam. */
function movesBetween(a, b) {
  return Math.abs(a.heaven - b.heaven) + Math.abs(a.earth - b.earth) +
    (a.extra === b.extra ? 0 : 1);
}

/* Animate rods to a target value, rightmost first so carries read
   leftwards. Returns bead moves. Caller supplies the carry count. */
async function animateTo(target) {
  const digits = digitsOf(target);
  let moves = 0;
  for (let i = RODS - 1; i >= 0; i--) {
    const next = rodForDigit(digits[i]);
    const m = movesBetween(rods[i], next);
    if (m > 0) {
      rods[i] = next;
      moves += m;
      render();
      await wait(240);
    } else {
      rods[i] = next;
    }
  }
  render();
  return moves;
}

function setCounters(beadMoves, carries, regOps) {
  totalBeadMoves += beadMoves;
  $("c-bead-moves").textContent = wordsWithNumeral(beadMoves);
  $("c-carries").textContent = wordsWithNumeral(carries);
  $("c-bead-ticks").textContent = wordsWithNumeral(beadMoves + carries);
  $("c-bead-total").textContent = wordsWithNumeral(totalBeadMoves);
  $("c-reg-ops").textContent = wordsWithNumeral(regOps);
  $("c-reg-ticks").textContent = wordsWithNumeral(regOps);
}

/* Register model: one ADD instruction plus one tick per binary carry;
   multiply = one shift/add per set bit of the multiplier. Labelled
   simulation model, deliberately simple. */
function registerAddOps(a, b) {
  let carries = 0, c = 0;
  for (let bit = 0; bit < 24; bit++) {
    const s = ((a >> bit) & 1) + ((b >> bit) & 1) + c;
    c = s >= 2 ? 1 : 0;
    if (c) carries++;
  }
  return 1 + carries;
}
function registerMultiplyOps(multiplier) {
  let ops = 0, m = multiplier;
  while (m > 0) { if (m & 1) ops += 2; else ops += 1; m >>= 1; }
  return Math.max(ops, 1);
}
function decimalCarries(a, b) {
  let carries = 0, c = 0;
  for (let i = 0; i < RODS; i++) {
    const s = (a % 10) + (b % 10) + c;
    c = s >= 10 ? 1 : 0;
    if (c) carries++;
    a = Math.floor(a / 10); b = Math.floor(b / 10);
  }
  return carries;
}

function operand() {
  const v = Math.floor(Number($("operand").value));
  if (!Number.isFinite(v) || v < 0 || v > MAX) return null;
  return v;
}
function refuse(msg) {
  log(msg);
  announce(msg);
  const el = $("check-result");
  el.textContent = msg;
  el.className = "verdict bad";
}
function clearSlipState() {
  slipInfo = null;
  const el = $("check-result");
  el.textContent = "No check run yet.";
  el.className = "verdict";
}

async function runOperation(kind) {
  if (busy) return;
  const op = operand();
  if (op === null) { refuse("Operand must be a whole number from 0 to 9,999,999."); return; }
  const before = expected;
  let target, carries = 0, regOps = 1;
  if (kind === "set") {
    target = op;
  } else if (kind === "add") {
    target = before + op;
    carries = decimalCarries(before, op);
    regOps = registerAddOps(before, op);
  } else { // multiply
    target = before * op;
    // partial-product carries: carries from adding each shifted partial
    let acc = 0, rest = op, shift = 1;
    while (rest > 0) {
      const partial = before * (rest % 10) * shift;
      carries += decimalCarries(acc % (MAX + 1), partial % (MAX + 1));
      acc += partial;
      rest = Math.floor(rest / 10);
      shift *= 10;
    }
    regOps = registerMultiplyOps(op);
  }
  if (target > MAX) {
    refuse("Overflow: " + before.toLocaleString("en-US") + " " +
      (kind === "add" ? "+" : "×") + " " + op.toLocaleString("en-US") +
      " exceeds the seven-rod board (9,999,999). Nothing moved.");
    return;
  }
  busy = true;
  setButtonsEnabled(false);
  clearSlipState();
  const moves = await animateTo(target);
  expected = target;
  setCounters(moves, carries, regOps);
  render();
  const verb = kind === "set" ? "Set to" : kind === "add" ? "Added" : "Multiplied by";
  const msg = verb + " " + op.toLocaleString("en-US") + ": board now shows " +
    words(target) + " (" + target.toLocaleString("en-US") + "). " +
    words(moves) + " bead moves, " + words(carries) + " carries; the register " +
    "model needed " + words(regOps) + " operations and showed nothing.";
  log(msg);
  announce(msg);
  busy = false;
  setButtonsEnabled(true);
}

function manualRod(i, delta) {
  if (busy) return;
  const place = Math.pow(10, RODS - 1 - i);
  const target = expected + delta * place;
  if (target < 0 || target > MAX) {
    refuse("That rod move would leave the board's range (0 to 9,999,999).");
    return;
  }
  clearSlipState();
  const digits = digitsOf(target);
  let moves = 0;
  rods = digits.map((d, j) => {
    const next = rodForDigit(d);
    moves += movesBetween(rods[j], next);
    return next;
  });
  expected = target;
  setCounters(moves, 0, 1);
  render();
  log("Manual move on the " + PLACES[i] + " rod: board shows " +
    words(target) + " (" + target.toLocaleString("en-US") + ").");
}

function injectSlip() {
  if (busy) return;
  if (slipInfo) { refuse("A slip is already on the board — check or repair it first."); return; }
  const kind = $("slip-kind").value;
  // Prefer a rod that makes the slip visible: a non-zero rod if one exists.
  const nonZero = rods.map((r, i) => (rodDigit(r) > 0 ? i : -1)).filter((i) => i >= 0);
  const pool = nonZero.length ? nonZero : rods.map((_, i) => i);
  const i = pool[Math.floor(Math.random() * pool.length)];
  if (kind === "impossible") {
    rods[i].extra = true;
    slipInfo = { kind, rod: i };
    log("Slip injected: a fifth earth bead appeared on the " + PLACES[i] +
      " rod. The ledger still says " + expected.toLocaleString("en-US") + ".");
  } else {
    // Plausible: one earth bead quietly joins/leaves the beam, rod stays legal.
    if (rods[i].earth < 4) rods[i].earth += 1;
    else if (rods[i].earth > 0) rods[i].earth -= 1;
    else rods[i].heaven = rods[i].heaven ? 0 : 1;
    slipInfo = { kind, rod: i };
    log("Slip injected: one bead quietly moved on the " + PLACES[i] +
      " rod. Every rod still looks legal; the ledger still says " +
      expected.toLocaleString("en-US") + ".");
  }
  render();
  announce("Slip injected on the " + PLACES[i] + " rod. Run the position check.");
  const el = $("check-result");
  el.textContent = "Slip on the board — now run “Check positions”.";
  el.className = "verdict";
}

/* Position check: canonical soroban legality per rod, then ledger compare.
   Returns {positionIssues, ledgerMatch}. */
function checkPositions() {
  const issues = [];
  rods.forEach((r, i) => {
    const earthCount = r.earth + (r.extra ? 1 : 0);
    if (earthCount > 4) {
      issues.push(PLACES[i] + " rod has " + words(earthCount) +
        " earth beads at the beam — a soroban rod only has four");
    }
    if (rodDigit(r) > 9) {
      issues.push(PLACES[i] + " rod reads " + words(rodDigit(r)) +
        ", above nine — a carry was missed");
    }
    if (r.heaven !== 0 && r.heaven !== 1) {
      issues.push(PLACES[i] + " rod has an illegal heaven bead state");
    }
  });
  return { positionIssues: issues, ledgerMatch: shownValue() === expected };
}

function runCheck() {
  const { positionIssues, ledgerMatch } = checkPositions();
  const el = $("check-result");
  let msg;
  if (positionIssues.length) {
    msg = "Position check FAILED — detected by bead position alone: " +
      positionIssues.join("; ") + ". Board shows " +
      shownValue().toLocaleString("en-US") + ", ledger says " +
      expected.toLocaleString("en-US") + ". Repair to the ledger to continue.";
    el.className = "verdict bad";
  } else if (!ledgerMatch) {
    msg = "Positions are all legal, so the position check PASSES — but the board " +
      "shows " + shownValue().toLocaleString("en-US") + " against a ledger of " +
      expected.toLocaleString("en-US") + ". A plausible slip is invisible to " +
      "positions alone; only the ledger comparison catches it.";
    el.className = "verdict bad";
  } else {
    msg = "Check passed: every rod is canonical (one heaven bead, at most four " +
      "earth beads, no digit above nine) and the board matches the ledger at " +
      words(expected) + " (" + expected.toLocaleString("en-US") + ").";
    el.className = "verdict good";
  }
  el.textContent = msg;
  log(msg);
  announce(msg);
}

async function repair() {
  if (busy) return;
  busy = true;
  setButtonsEnabled(false);
  const moves = await animateTo(expected);
  clearSlipState();
  setCounters(moves, 0, 1);
  render();
  const msg = "Repaired to the ledger: board shows " + words(expected) +
    " (" + expected.toLocaleString("en-US") + ") after " + words(moves) +
    " bead moves.";
  log(msg);
  announce(msg);
  busy = false;
  setButtonsEnabled(true);
}

async function reset() {
  if (busy) return;
  busy = true;
  setButtonsEnabled(false);
  clearSlipState();
  const moves = await animateTo(0);
  expected = 0;
  setCounters(moves, 0, 1);
  render();
  log("Reset: all beads away from the beam, board shows zero.");
  announce("Board reset to zero.");
  busy = false;
  setButtonsEnabled(true);
}

function setButtonsEnabled(on) {
  ["btn-set", "btn-add", "btn-multiply", "btn-reset",
   "btn-slip", "btn-check", "btn-repair"].forEach((id) => { $(id).disabled = !on; });
}

function init() {
  buildBoard();
  render();
  setCounters(0, 0, 0);
  $("btn-set").addEventListener("click", () => runOperation("set"));
  $("btn-add").addEventListener("click", () => runOperation("add"));
  $("btn-multiply").addEventListener("click", () => runOperation("multiply"));
  $("btn-reset").addEventListener("click", reset);
  $("btn-slip").addEventListener("click", injectSlip);
  $("btn-check").addEventListener("click", runCheck);
  $("btn-repair").addEventListener("click", repair);
  const toggle = $("motion-toggle");
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    toggle.checked = true;
    document.body.classList.add("reduced-motion");
  }
  toggle.addEventListener("change", () => {
    document.body.classList.toggle("reduced-motion", toggle.checked);
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    const tag = (ev.target && ev.target.tagName) || "";
    if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
    const key = ev.key.toLowerCase();
    if (key === "a") runOperation("add");
    else if (key === "m") runOperation("multiply");
    else if (key === "s") injectSlip();
    else if (key === "c") runCheck();
    else if (key === "r") reset();
  });
  log("Simulation ready: seven soroban rods at zero. Try Set 137, then Add, " +
    "then inject a slip and check positions.");
  // Loading state ends only once the board is built and wired.
  $("loading").hidden = true;
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
