"use strict";
/* Typewriter Protocol — illustrative browser mirror of the core model.
   Slot adjacency from layout order; jam probability rises as the inter-key
   interval shrinks for adjacent slots; unjam / carriage / shift costs;
   ribbon depletion, fading, reversal, replacement. Seeded (42) so layout
   comparisons replay identical text and random draws. */

const LAYOUTS = {
  qwerty:       ["qwertyuiop", "asdfghjkl", "zxcvbnm"],
  dvorak:       ["pyfgcrl", "aoeuidhtns", "qjkxbmwvz"],
  colemak:      ["qwfpgjluy", "arstdhneio", "zxcvbkm"],
  alphabetical: ["abcdefghij", "klmnopqrst", "uvwxyz"],
};
const SAMPLE =
  "The quick brown fox jumps over the lazy dog. Pack my box with five " +
  "dozen liquor jugs. How vexingly quick daft zebras jump! Sphinx of " +
  "black quartz, judge my vow. Bright vixens jump; dozy fowl quack. ";
const LINE = 42;              // characters per line before carriage return
const UNJAM_S = 2.6, CARRIAGE_S = 0.85, SHIFT_S = 0.16;
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

const $ = id => document.getElementById(id);
const els = { layout:$("layout"), speed:$("speed"), speedOut:$("speedOut"),
  play:$("play"), step:$("step"), reset:$("reset"), own:$("own"),
  carriage:$("carriage"), paper:$("paper"), ribbon:$("ribbon"),
  spoolL:$("spoolL").firstElementChild, spoolR:$("spoolR").firstElementChild,
  ribbonCaption:$("ribbonCaption"), basket:$("basket"), keys:$("keys"),
  jamBanner:$("jamBanner"), log:$("log"), logEmpty:$("logEmpty") };
const counters = { chars:$("cChars"), jams:$("cJams"), jamRate:$("cJamRate"),
  eff:$("cEff"), carriage:$("cCarriage"), faded:$("cFaded"),
  ribbon:$("cRibbon"), time:$("cTime") };

function mulberry32(seed){ return function(){ seed|=0; seed=seed+0x6D2B79F5|0;
  let t=Math.imul(seed^seed>>>15,1|seed);
  t=t+Math.imul(t^t>>>7,61|t)^t;
  return ((t^t>>>14)>>>0)/4294967296; }; }

let S;
function freshState(){
  return { rng: mulberry32(42), pos: 0, col: 0, lineChars: [],
    chars:0, jams:0, faded:0, carriageReturns:0, simTime:0,
    ink:100, reversed:false, ribbonEvents:0, spoolAngle:0,
    prevSlot:null, prevChar:null, playing:false, timer:null, jammed:false };
}

function slotOf(ch){
  const rows = LAYOUTS[els.layout.value];
  let slot = 0;
  for (const row of rows){ const i = row.indexOf(ch);
    if (i >= 0) return slot + i; slot += row.length; }
  return null;
}
function nominalWpm(){ return +els.speed.value; }
function intervalS(){ return 60 / (nominalWpm() * 5); } // 5 chars = 1 word

/* ---------- rendering: keys + typebar basket ---------- */
const keyEls = {}, barEls = {};
function buildMachine(){
  els.keys.innerHTML = ""; els.basket.innerHTML = "";
  for (const k in keyEls) delete keyEls[k];
  for (const k in barEls) delete barEls[k];
  const rows = LAYOUTS[els.layout.value];
  const flat = rows.join("");
  const NS = "http://www.w3.org/2000/svg";
  // print point at top centre; pivots fan along an arc at the bottom
  const dot = document.createElementNS(NS,"circle");
  dot.setAttribute("cx",320); dot.setAttribute("cy",26); dot.setAttribute("r",7);
  dot.setAttribute("class","printdot"); els.basket.appendChild(dot);
  const label = document.createElementNS(NS,"text");
  label.setAttribute("x",336); label.setAttribute("y",30);
  label.textContent = "print point"; els.basket.appendChild(label);
  [...flat].forEach((ch, i) => {
    const t = flat.length === 1 ? .5 : i/(flat.length-1);
    const px = 40 + t*560, py = 178 - Math.sin(t*Math.PI)*26;
    const line = document.createElementNS(NS,"line");
    line.setAttribute("x1",px); line.setAttribute("y1",py);
    // rest position: tip below print point, fanned out
    line.setAttribute("x2",320 + (px-320)*0.42);
    line.setAttribute("y2",86 + Math.abs(t-.5)*34);
    line.dataset.px = px; line.dataset.py = py;
    els.basket.appendChild(line); barEls[ch] = line;
    const pivot = document.createElementNS(NS,"circle");
    pivot.setAttribute("cx",px); pivot.setAttribute("cy",py);
    pivot.setAttribute("r",3); els.basket.appendChild(pivot);
  });
  rows.forEach(row => {
    const div = document.createElement("div"); div.className = "key-row";
    [...row].forEach(ch => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "key"; b.textContent = ch;
      b.setAttribute("aria-label", "Strike key " + ch.toUpperCase());
      b.addEventListener("click", () => strike(ch));
      div.appendChild(b); keyEls[ch] = b;
    });
    els.keys.appendChild(div);
  });
  const div = document.createElement("div"); div.className = "key-row";
  const sp = document.createElement("button");
  sp.type = "button"; sp.className = "key space"; sp.textContent = "space";
  sp.setAttribute("aria-label","Strike space bar");
  sp.addEventListener("click", () => strike(" "));
  div.appendChild(sp); keyEls[" "] = sp; els.keys.appendChild(div);
}

function swingBar(ch, jammed){
  const bar = barEls[ch]; if (!bar) return;
  bar.classList.add("active");
  if (!reduced){
    // rotate about its pivot so the tip reaches the print point (320,26)
    const px = +bar.dataset.px, py = +bar.dataset.py;
    const rest = Math.atan2(+bar.getAttribute("y2")-py, +bar.getAttribute("x2")-px);
    const hit  = Math.atan2(26-py, 320-px);
    const deg  = (hit-rest)*180/Math.PI * (jammed ? 0.55 : 1);
    bar.style.transformOrigin = px+"px "+py+"px";
    bar.style.transform = "rotate("+deg+"deg)";
    setTimeout(() => { bar.style.transform = ""; }, jammed ? 650 : 150);
  }
  setTimeout(() => bar.classList.remove("active"), jammed ? 700 : 220);
}
function pressKey(ch, jammed){
  const k = keyEls[ch]; if (!k) return;
  k.classList.add(jammed ? "jammed" : "struck");
  setTimeout(() => k.classList.remove("struck","jammed"), jammed ? 700 : 160);
}

function renderPaper(){
  els.paper.innerHTML = "";
  const lines = S.lineChars.slice(-6);
  lines.forEach((line, li) => {
    line.forEach(c => {
      const s = document.createElement("span");
      s.textContent = c.ch; s.style.opacity = c.opacity.toFixed(2);
      els.paper.appendChild(s);
    });
    if (li < lines.length-1) els.paper.appendChild(document.createTextNode("\n"));
  });
  const cur = document.createElement("span");
  cur.className = "cursor"; cur.textContent = "▌";
  els.paper.appendChild(cur);
  // carriage slides left as the column advances; returns at line end
  els.carriage.style.transform =
    "translateX(" + (-S.col * 4.2) + "px)";
}
function ribbonStateWord(){
  if (S.ink >= 70) return "Fresh";
  if (S.ink >= 45) return "Fading";
  if (S.ink >= 25) return "Faint";
  return "Nearly dry";
}
function renderCounters(){
  counters.chars.textContent = S.chars;
  counters.jams.textContent = S.jams;
  counters.jamRate.textContent =
    S.chars ? (S.jams*1000/S.chars).toFixed(1) : "0.0";
  counters.eff.textContent = S.simTime > 0 && S.chars
    ? (S.chars/5/(S.simTime/60)).toFixed(1) : "—";
  counters.carriage.textContent = S.carriageReturns;
  counters.faded.textContent = S.faded;
  counters.ribbon.textContent =
    ribbonStateWord() + " · " + Math.round(S.ink) + "%";
  counters.time.textContent = S.simTime.toFixed(1) + "s";
  els.ribbonCaption.textContent = "Ribbon: " + ribbonStateWord().toLowerCase() +
    ", ink " + Math.round(S.ink) + "%" +
    (S.reversed ? " (reversed once)" : "");
  els.ribbon.style.opacity = (0.25 + 0.75*S.ink/100).toFixed(2);
  const dir = S.reversed ? -1 : 1;
  els.spoolL.style.transform = "rotate(" + (dir*S.spoolAngle) + "deg)";
  els.spoolR.style.transform = "rotate(" + (-dir*S.spoolAngle) + "deg)";
}
function logEvent(text, isJam){
  els.logEmpty.hidden = true;
  const li = document.createElement("li");
  li.textContent = text; if (isJam) li.className = "jam";
  els.log.prepend(li);
  while (els.log.children.length > 40) els.log.lastChild.remove();
}

/* ---------- the strike: one character through the protocol ---------- */
function strike(raw){
  if (S.jammed) return "jammed";
  const isUpper = raw >= "A" && raw <= "Z";
  const ch = raw.toLowerCase();
  const slot = slotOf(ch);
  S.simTime += intervalS();
  if (isUpper){ S.simTime += SHIFT_S; }

  // jam check: adjacent slots + short interval
  if (slot !== null && S.prevSlot !== null && ch !== S.prevChar){
    const dist = Math.abs(slot - S.prevSlot);
    const intervalMs = intervalS()*1000;
    let p = 0;
    if (dist === 1) p = Math.max(0, (210-intervalMs)/210) * 0.42;
    else if (dist === 2) p = Math.max(0, (150-intervalMs)/150) * 0.10;
    if (p > 0 && S.rng() < p){
      S.jams++; S.simTime += UNJAM_S; S.jammed = true;
      swingBar(ch, true); swingBar(S.prevChar, true);
      pressKey(ch, true); pressKey(S.prevChar, true);
      const msg = "JAM — the “" + S.prevChar.toUpperCase() + "” and “" +
        ch.toUpperCase() + "” typebars collided on the way to the print " +
        "point (neighbouring slots, " + Math.round(intervalMs) +
        " ms apart). The character was not printed; unjamming costs " +
        UNJAM_S.toFixed(1) + " s of simulated time.";
      els.jamBanner.textContent = msg; els.jamBanner.hidden = false;
      logEvent(msg, true);
      S.prevSlot = slot; S.prevChar = ch;
      renderCounters();
      setTimeout(() => { S.jammed = false; els.jamBanner.hidden = true; },
                 reduced ? 350 : 750);
      return "jam";
    }
  }

  // print it
  if (!S.lineChars.length) S.lineChars.push([]);
  const opacity = 0.32 + 0.68*(S.ink/100);
  if (S.ink < 50 && raw !== " ") S.faded++;
  S.lineChars[S.lineChars.length-1].push(
    { ch: raw === " " ? " " : (isUpper ? raw : ch), opacity });
  S.chars++; S.col++;
  S.ink = Math.max(0, S.ink - 0.22);
  S.spoolAngle += 14;
  swingBar(ch, false); pressKey(raw === " " ? " " : ch, false);
  if (slot !== null){ S.prevSlot = slot; S.prevChar = ch; }

  // ribbon lifecycle
  if (S.ink < 38 && !S.reversed){
    S.reversed = true; S.ribbonEvents++; S.ink = 58; S.simTime += 4;
    logEvent("Ribbon reversed — spools now wind the other way to use the " +
      "fresh edge; ink back to 58%, 4.0 s of simulated time spent.", false);
  } else if (S.ink < 22 && S.reversed){
    S.reversed = false; S.ribbonEvents++; S.ink = 100; S.simTime += 20;
    logEvent("Ribbon replaced — a fresh ribbon fitted, ink 100%, " +
      "20.0 s of simulated time spent.", false);
  }

  // carriage return
  if (S.col >= LINE){
    S.col = 0; S.carriageReturns++; S.simTime += CARRIAGE_S;
    S.lineChars.push([]);
    logEvent("Carriage return — line full at " + LINE +
      " characters; the carriage is thrown back (" +
      CARRIAGE_S.toFixed(2) + " s) and a new line begins.", false);
  }
  renderPaper(); renderCounters();
  return "ok";
}

/* ---------- playback ---------- */
function tick(){
  if (!S.playing) return;
  const ch = SAMPLE[S.pos % SAMPLE.length]; S.pos++;
  strike(ch);
  const delay = Math.max(45, intervalS()*1000);
  S.timer = setTimeout(tick, S.jammed ? delay + 800 : delay);
}
function setPlaying(on){
  S.playing = on;
  els.play.textContent = on ? "⏸ Pause" : "▶ Type the sample text";
  clearTimeout(S.timer);
  if (on) tick();
}
function reset(announce){
  const wasPlaying = S && S.playing;
  clearTimeout(S && S.timer);
  S = freshState();
  els.jamBanner.hidden = true;
  els.log.innerHTML = ""; els.logEmpty.hidden = false;
  buildMachine(); renderPaper(); renderCounters();
  els.play.textContent = "▶ Type the sample text";
  if (announce) logEvent("Reset — seed 42, " + els.layout.value +
    " layout, identical sample text and random draws.", false);
  if (wasPlaying) setPlaying(true);
}

els.play.addEventListener("click", () => setPlaying(!S.playing));
els.step.addEventListener("click", () => {
  setPlaying(false);
  strike(SAMPLE[S.pos % SAMPLE.length]); S.pos++;
});
els.reset.addEventListener("click", () => reset(true));
els.layout.addEventListener("change", () => {
  reset(false);
  logEvent("Layout switched to " + els.layout.value +
    " and reset to seed 42 — same text, same draws, different slot " +
    "neighbours. Compare the jam count.", false);
});
els.speed.addEventListener("input", () => {
  els.speedOut.textContent = nominalWpm() + " wpm nominal";
});
els.own.addEventListener("keydown", e => {
  if (e.key.length === 1){ strike(e.key); }
  else if (e.key === "Enter"){ e.preventDefault();
    S.col = LINE; strike(" "); }
});

reset(false);
