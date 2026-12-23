"use strict";
/*
 * Codebase Ecosystem — in-browser simulation.
 * A miniature mirror of the core rules (ecosystem/model.py):
 * fitness, energy/starvation, reproduction with mutation, speciation,
 * cooperation, carrying capacity, and managed pruning vs static
 * accumulation. Deterministic for a given seed. No network, no storage.
 */

var SEED = 42;
var INITIAL_POPULATION = 60;
var CARRYING_CAPACITY = 90;
var DEAD_USAGE = 0.05;
var GENERATION_MS = 900;

var SPECIES = [
  { name: "parser",    colour: "#2e7d5b" },
  { name: "renderer",  colour: "#3a6ea5" },
  { name: "storage",   colour: "#8a5aa8" },
  { name: "network",   colour: "#c26d2d" },
  { name: "auth",      colour: "#b03a5b" },
  { name: "util",      colour: "#5b8a3c" },
  { name: "legacy",    colour: "#7a6a3a" }
];
var NEW_SPECIES_COLOURS = ["#2d8a8a", "#a83a7d", "#4a5ac2", "#8a3a2d", "#3c7a4a", "#6d2dc2"];

/* Deterministic RNG (mulberry32) so Reset always replays the same world. */
function makeRng(seed) {
  var state = seed >>> 0;
  return function () {
    state = (state + 0x6d2b79f5) >>> 0;
    var t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clamp01(v) { return Math.max(0, Math.min(1, v)); }

/* Fitness: usage * quality, scaled down by size. Dead code (usage ~ 0)
 * has fitness ~ 0 however good it once was. */
function fitness(m) {
  if (!m.alive) return 0;
  return (m.usage * m.quality) / (1 + m.size / 900);
}

function isDead(m) { return !m.alive || m.usage < DEAD_USAGE; }

var nextId = 1;
function makeModule(rng, species, overrides) {
  var m = {
    id: nextId++,
    name: species + "-" + nextId,
    species: species,
    size: Math.round(60 + rng() * 900),
    usage: clamp01(0.15 + rng() * 0.85),
    quality: clamp01(0.3 + rng() * 0.7),
    age: 0,
    energy: 1.0,
    alive: true,
    deadFor: 0,
    deps: [],
    x: 0.05 + rng() * 0.9,
    y: 0.08 + rng() * 0.84,
    vx: (rng() - 0.5) * 0.012,
    vy: (rng() - 0.5) * 0.012
  };
  if (overrides) for (var k in overrides) m[k] = overrides[k];
  return m;
}

function generate(rng, n) {
  var modules = [];
  for (var i = 0; i < n; i++) {
    var species = SPECIES[Math.floor(rng() * SPECIES.length)].name;
    var m = makeModule(rng, species);
    if (rng() < 0.22) { m.usage = rng() * 0.04; m.energy = 0.45; } // some start dead and hungry
    if (species === "legacy") { m.usage *= 0.35; m.size = Math.round(m.size * 1.6); }
    modules.push(m);
  }
  // Dependencies: each module may depend on up to two others (by id).
  modules.forEach(function (m) {
    var count = Math.floor(rng() * 3);
    for (var j = 0; j < count; j++) {
      var dep = modules[Math.floor(rng() * modules.length)];
      if (dep.id !== m.id && m.deps.indexOf(dep.id) === -1) m.deps.push(dep.id);
    }
  });
  return modules;
}

function Ecosystem(managed) {
  this.managed = managed;
  this.rng = makeRng(SEED);
  nextId = 1;
  this.modules = generate(this.rng, INITIAL_POPULATION);
  this.generation = 0;
  this.speciations = 0;
  this.pruned = 0;
  this.starved = 0;
}

Ecosystem.prototype.step = function () {
  var rng = this.rng;
  var byId = {};
  this.modules.forEach(function (m) { byId[m.id] = m; });

  // Ageing, energy gain/loss by fitness, cooperation, starvation.
  var self = this;
  this.modules.forEach(function (m) {
    if (!m.alive) { m.deadFor++; return; }
    m.age++;
    var f = fitness(m);
    var delta = (f - 0.14) * 1.2;
    // Cooperation bonus: deps alive and fit feed their dependents.
    var fitDeps = m.deps.filter(function (id) {
      var d = byId[id];
      return d && d.alive && fitness(d) > 0.2;
    }).length;
    delta += fitDeps * 0.06;
    m.energy += delta;
    m.size = Math.round(m.size * (self.managed ? 1.004 : 1 + rng() * 0.01)); // sizes drift up, faster when static
    if (m.energy <= 0) {                          // starvation death
      m.alive = false;
      m.energy = 0;
      m.deadFor = 0;
      self.starved++;
    }
  });

  if (this.managed) {
    // Pruning: dead modules are removed after two generations on display.
    var before = this.modules.length;
    this.modules = this.modules.filter(function (m) {
      return m.alive || m.deadFor < 2;
    });
    this.pruned += before - this.modules.length;

    // Reproduction: high-fitness modules spawn mutated variants.
    var speciesCounts = {};
    this.modules.forEach(function (m) {
      if (m.alive) speciesCounts[m.species] = (speciesCounts[m.species] || 0) + 1;
    });
    var aliveCount = Math.max(1, this.modules.filter(function (m) { return m.alive; }).length);
    var parents = this.modules.filter(function (m) {
      // Frequency-dependent selection: a crowded species reproduces less,
      // which is what keeps several species alive instead of a monoculture.
      var share = (speciesCounts[m.species] || 0) / aliveCount;
      return m.alive && fitness(m) > 0.20 && rng() < 0.22 * (1 - share);
    });
    var offspring = [];
    parents.forEach(function (p) {
      var dUsage = (rng() - 0.5) * 0.36;
      var dQuality = (rng() - 0.5) * 0.36;
      var species = p.species;
      // Speciation: a large mutation founds a new species.
      if (Math.abs(dUsage) + Math.abs(dQuality) > 0.34) {
        species = p.species + "-v" + (++self.speciations);
      }
      offspring.push(makeModule(rng, species, {
        size: Math.max(40, Math.round(p.size * (0.85 + rng() * 0.4))),
        usage: clamp01(p.usage + dUsage),
        quality: clamp01(p.quality + dQuality),
        deps: p.deps.slice(),
        x: Math.max(0.03, Math.min(0.97, p.x + (rng() - 0.5) * 0.08)),
        y: Math.max(0.05, Math.min(0.95, p.y + (rng() - 0.5) * 0.08))
      }));
    });
    this.modules = this.modules.concat(offspring);

    // Competition: over carrying capacity, the lowest-fitness living
    // modules are culled. Dead modules stay until pruning removes them,
    // so the grey dead are visible before they disappear.
    while (this.modules.length > CARRYING_CAPACITY) {
      var weakest = -1;
      for (var i = 0; i < this.modules.length; i++) {
        if (this.modules[i].alive &&
            (weakest === -1 || fitness(this.modules[i]) < fitness(this.modules[weakest]))) {
          weakest = i;
        }
      }
      if (weakest === -1) break;
      this.modules.splice(weakest, 1);
    }
  }
  // Static mode: no pruning, no reproduction — dead code accumulates.

  this.generation++;
  return this.metrics();
};

Ecosystem.prototype.metrics = function () {
  var pop = this.modules.length;
  var dead = this.modules.filter(isDead).length;
  var counts = {};
  this.modules.forEach(function (m) {
    if (m.alive) counts[m.species] = (counts[m.species] || 0) + 1;
  });
  var aliveTotal = Object.keys(counts).reduce(function (s, k) { return s + counts[k]; }, 0);
  var diversity = 0;                              // Shannon index over species
  Object.keys(counts).forEach(function (k) {
    var p = counts[k] / Math.max(aliveTotal, 1);
    diversity -= p * Math.log(p);
  });
  var totalSize = this.modules.reduce(function (s, m) { return s + m.size; }, 0);
  var meanFitness = pop
    ? this.modules.reduce(function (s, m) { return s + fitness(m); }, 0) / pop
    : 0;
  var deadFraction = pop ? dead / pop : 0;
  return {
    generation: this.generation,
    population: pop,
    dead: dead,
    deadFraction: deadFraction,
    diversity: diversity,
    speciesAlive: Object.keys(counts).length,
    counts: counts,
    totalSize: totalSize,
    meanFitness: meanFitness,
    // Modelled, not measured: total_size * (1 + dead_fraction) / max(diversity, 0.1)
    changeCost: totalSize * (1 + deadFraction) / Math.max(diversity, 0.1)
  };
};

/* ------------------------------ UI ------------------------------ */

var canvas = document.getElementById("ecosystem");
var ctx = canvas.getContext("2d");
var loading = document.getElementById("loading");
var playButton = document.getElementById("play-pause");
var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

var eco = new Ecosystem(true);
var playing = false;
var timer = null;
var colourCache = {};
SPECIES.forEach(function (s) { colourCache[s.name] = s.colour; });

function colourFor(species) {
  if (!colourCache[species]) {
    var idx = Object.keys(colourCache).length % NEW_SPECIES_COLOURS.length;
    colourCache[species] = NEW_SPECIES_COLOURS[idx];
  }
  return colourCache[species];
}

function radiusFor(m) { return 4 + Math.sqrt(m.size) * 0.55; }

function draw() {
  var w = canvas.width, h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  eco.modules.forEach(function (m) {
    var x = m.x * w, y = m.y * h, r = radiusFor(m);
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    if (isDead(m)) {
      ctx.fillStyle = "#8d8d8d";
      ctx.fill();
      ctx.strokeStyle = "#555555";
      ctx.stroke();
      // A cross, so dead is not signalled by colour alone.
      ctx.beginPath();
      ctx.moveTo(x - r * 0.6, y - r * 0.6); ctx.lineTo(x + r * 0.6, y + r * 0.6);
      ctx.moveTo(x + r * 0.6, y - r * 0.6); ctx.lineTo(x - r * 0.6, y + r * 0.6);
      ctx.strokeStyle = "#333333";
      ctx.lineWidth = 1.6;
      ctx.stroke();
      ctx.lineWidth = 1;
    } else {
      ctx.fillStyle = colourFor(m.species);
      ctx.globalAlpha = 0.55 + 0.45 * Math.min(1, fitness(m) * 2);
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.strokeStyle = "rgba(0,0,0,0.35)";
      ctx.stroke();
    }
  });
}

function drift() {
  if (reducedMotion.matches) return;             // no ambient motion
  eco.modules.forEach(function (m) {
    m.x += m.vx; m.y += m.vy;
    if (m.x < 0.03 || m.x > 0.97) m.vx *= -1;
    if (m.y < 0.05 || m.y > 0.95) m.vy *= -1;
    m.x = Math.max(0.03, Math.min(0.97, m.x));
    m.y = Math.max(0.05, Math.min(0.95, m.y));
  });
}

function deadWords(frac) {
  if (frac === 0) return "none of the codebase is dead";
  if (frac < 0.1) return "a small share of the codebase is dead";
  if (frac < 0.3) return "a noticeable share of the codebase is dead";
  if (frac < 0.6) return "much of the codebase is dead";
  return "most of the codebase is dead";
}

function diversityWords(d, speciesAlive) {
  if (speciesAlive <= 1) return "a monoculture — one species remains";
  if (d < 1) return "low diversity — a few species dominate";
  if (d < 1.8) return "moderate diversity across species";
  return "high diversity — many species share the codebase";
}

function setText(id, text) { document.getElementById(id).textContent = text; }

function render() {
  var m = eco.metrics();
  draw();
  setText("readout-generation", String(m.generation));
  setText("readout-mode", eco.managed
    ? "Managed — dead modules are pruned and fit modules reproduce"
    : "Static — no pruning, no spreading; dead code accumulates");
  setText("readout-population", m.population + " modules (" + (m.population - m.dead) + " alive, " + m.dead + " dead)");
  setText("readout-dead", Math.round(m.deadFraction * 100) + "% — " + deadWords(m.deadFraction));
  setText("readout-diversity", m.diversity.toFixed(2) + " — " + diversityWords(m.diversity, m.speciesAlive) +
    " (" + m.speciesAlive + " living species)");
  setText("readout-fitness", m.meanFitness.toFixed(3));
  setText("readout-size", m.totalSize.toLocaleString("en-GB") + " lines of code");
  setText("readout-cost", Math.round(m.changeCost).toLocaleString("en-GB") + " (modelled units)");
  setText("summary",
    "Generation " + m.generation + ", " + (eco.managed ? "managed" : "static") + " mode: " +
    m.population + " modules, " + Math.round(m.deadFraction * 100) + "% dead (" +
    deadWords(m.deadFraction) + "), diversity " + m.diversity.toFixed(2) + " (" +
    diversityWords(m.diversity, m.speciesAlive) + "). " +
    eco.starved + " starved so far, " + eco.pruned + " pruned, " +
    eco.speciations + " new species founded.");
  canvas.setAttribute("aria-label",
    "Canvas of module organisms at generation " + m.generation + ": " + m.population +
    " modules, " + m.dead + " dead (grey with a cross), " + m.speciesAlive +
    " living species. Radius shows module size, colour shows species. " +
    "The readouts below state the same information in words.");

  var legend = document.getElementById("legend-list");
  legend.innerHTML = "";
  Object.keys(m.counts).sort().forEach(function (species) {
    var li = document.createElement("li");
    var swatch = document.createElement("span");
    swatch.className = "swatch";
    swatch.style.background = colourFor(species);
    swatch.setAttribute("aria-hidden", "true");
    li.appendChild(swatch);
    li.appendChild(document.createTextNode(
      species + ": " + m.counts[species] + " living module" + (m.counts[species] === 1 ? "" : "s")));
    legend.appendChild(li);
  });
  var deadLi = document.createElement("li");
  var deadSwatch = document.createElement("span");
  deadSwatch.className = "swatch";
  deadSwatch.style.background = "#8d8d8d";
  deadSwatch.setAttribute("aria-hidden", "true");
  deadLi.appendChild(deadSwatch);
  deadLi.appendChild(document.createTextNode("dead code (grey, crossed): " + m.dead + " modules"));
  legend.appendChild(deadLi);
}

function setPlaying(next) {
  playing = next;
  playButton.textContent = playing ? "Pause" : "Play";
  playButton.setAttribute("aria-pressed", String(playing));
  if (timer) { clearInterval(timer); timer = null; }
  if (playing) {
    timer = setInterval(function () {
      eco.step();
      drift();
      render();
    }, GENERATION_MS);
  }
}

function reset() {
  var managed = document.getElementById("mode-managed").checked;
  eco = new Ecosystem(managed);
  render();
}

playButton.addEventListener("click", function () { setPlaying(!playing); });
document.getElementById("step").addEventListener("click", function () {
  setPlaying(false);
  eco.step();
  drift();
  render();
});
document.getElementById("reset").addEventListener("click", function () {
  setPlaying(false);
  reset();
});
["mode-managed", "mode-static"].forEach(function (id) {
  document.getElementById(id).addEventListener("change", function () {
    // Switching mode keeps the current world; only the rules change,
    // so managed pruning vs static accumulation can be compared live.
    eco.managed = document.getElementById("mode-managed").checked;
    render();
  });
});

document.addEventListener("keydown", function (event) {
  var tag = (event.target && event.target.tagName) || "";
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
  if (event.key === " " && tag !== "BUTTON") {
    event.preventDefault();
    setPlaying(!playing);
  } else if (event.key === "s" || event.key === "S") {
    setPlaying(false); eco.step(); drift(); render();
  } else if (event.key === "r" || event.key === "R") {
    setPlaying(false); reset();
  } else if (event.key === "m" || event.key === "M") {
    var managedRadio = document.getElementById("mode-managed");
    var staticRadio = document.getElementById("mode-static");
    if (managedRadio.checked) { staticRadio.checked = true; }
    else { managedRadio.checked = true; }
    eco.managed = managedRadio.checked;
    render();
  }
});

/* Loading state first: the overlay is in the HTML; swap it for the
 * first rendered generation once the script has initialised. Reduced
 * motion means no autoplay and no drift — the user steps manually. */
requestAnimationFrame(function () {
  render();
  loading.hidden = true;
  if (!reducedMotion.matches) setPlaying(true);
});
