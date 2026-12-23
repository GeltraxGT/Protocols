'use strict';
/* Mirage Protocol demo — in-browser simulation mirroring CONTRACT.md.
   RESEARCH TOY: toy layering model, not cryptography, protects no one. */

const DAYS = 180;
const SEED = 42;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------- seeded RNG (mulberry32) ---------- */
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* Identical seeded demand for every policy/scenario combination.
   Generated once from seed 42; toggles never re-roll the dice. */
const TRACE = (() => {
  const rng = mulberry32(SEED);
  const days = [];
  for (let d = 0; d < DAYS; d++) {
    const weekend = (d % 7 === 5 || d % 7 === 6);
    days.push({
      realMsgs: Math.max(0, Math.round((weekend ? 3 : 7) + (rng() - 0.35) * 8)),
      realKB: 40 + rng() * 260,
      upkeepChance: rng(),          // would the owner bother today?
      upkeepKB: 20 + rng() * 120,   // decoy activity size if they do
      observerNoise: rng(),         // metadata richness that day
      mismatch: rng(),              // behavioural mismatch signal
    });
  }
  return days;
})();

const SCENARIOS = {
  casual:        { label: 'Casual', scrutiny: 0.15, metadata: 0.25, decay: 0.0006, diligence: 0.34, fatigue: 0.25, age: 0.4,
                   note: 'Nobody is really looking. The honest question is whether the overhead buys anything at all.' },
  coercion:      { label: 'Coercion', scrutiny: 0.85, metadata: 0.40, decay: 0.0008, diligence: 0.40, fatigue: 0.35, age: 0.6, eventDay: 45,
                   note: 'On day forty-five, disclosure of a key is demanded. What the duress key shows must carry the whole story — try the toggle.' },
  forensic:      { label: 'Forensic', scrutiny: 1.00, metadata: 0.55, decay: 0.0011, diligence: 0.38, fatigue: 0.40, age: 0.8, eventDay: 60,
                   note: 'On day sixty the device is imaged and the decoy analysed: timestamps, wear, free space, habits. Staleness is evidence.' },
  long_term:     { label: 'Long term', scrutiny: 0.45, metadata: 0.45, decay: 0.0013, diligence: 0.36, fatigue: 0.90, age: 2.6,
                   note: 'Months of ordinary life. Diligence fatigues, the decoy ages, and a volume nobody lives in starts to look staged.' },
  metadata_rich: { label: 'Metadata-rich', scrutiny: 0.70, metadata: 1.00, decay: 0.0009, diligence: 0.34, fatigue: 0.50, age: 0.8,
                   note: 'A network observer sees timing, sizes and contacts — never content, and often that is enough.' },
};

const POLICIES = {
  plain:          { label: 'Plain E2E', decoy: false, cover: false },
  deniable:       { label: 'Deniable (decoy volume)', decoy: true, cover: false },
  deniable_mirage:{ label: 'Deniable + traffic mirage', decoy: true, cover: true },
};

/* ---------- simulation ---------- */
function simulate(policyKey, scenarioKey, maintain) {
  const pol = POLICIES[policyKey];
  const sc = SCENARIOS[scenarioKey];
  let believability = pol.decoy ? 0.94 : 0;
  let hazard = 0, maintenance = 0, realDelivered = 0, decoyPresented = 0;
  let bytes = 0, plainBytes = 0, leakSum = 0, minBeliev = believability;
  let lastUpkeep = 0;
  const series = [{ day: 0, believability, detection: 0, maintenance, realDelivered,
                    decoyPresented, overhead: 1, metadataLeak: 0, usability: pol.decoy ? 0.5 : 0.05 }];
  for (let d = 1; d <= DAYS; d++) {
    const t = TRACE[d - 1];
    realDelivered += t.realMsgs;
    plainBytes += t.realKB + 2;
    bytes += t.realKB + 2;

    /* decoy upkeep: diligence fatigues over months */
    const diligence = maintain ? sc.diligence * (1 - sc.fatigue * (d / DAYS)) : 0;
    const keptUp = pol.decoy && t.upkeepChance < diligence;
    if (keptUp) {
      maintenance += 1;
      decoyPresented += 1 + Math.round(t.upkeepKB / 60);
      lastUpkeep = d;
      believability += 0.16 * (1 - believability);
      bytes += t.upkeepKB + 90; // decoy traffic + volume padding to stay plausible
    } else if (pol.decoy) {
      bytes += 70; // idle padding so the container does not visibly shrink
    }
    if (pol.cover) bytes += 320 + t.observerNoise * 80; // cover traffic, busy day or not

    /* believability decay: staleness + behavioural mismatch */
    if (pol.decoy) {
      const staleDays = d - lastUpkeep;
      const mismatch = Math.max(0, (t.realMsgs - 6)) / 80 * t.mismatch;
      believability -= sc.decay * (1 + sc.age * (d / DAYS)) + Math.min(0.002, staleDays * 0.00004) + mismatch;
      if (pol.cover) believability -= 0.0004; // mirage rhythm never quite matches a life
      believability = Math.max(0.02, Math.min(0.97, believability));
      minBeliev = Math.min(minBeliev, believability);
    }

    /* metadata leak: a decoy volume barely dents it; cover traffic helps, at a price */
    const leakToday = Math.min(1, sc.metadata * (pol.cover ? 0.58 : pol.decoy ? 0.96 : 1) * (0.75 + t.observerNoise * 0.5));
    leakSum += leakToday;

    /* detection hazard: scrutiny × (stale decoy, mismatch, metadata) */
    let h;
    if (!pol.decoy) {
      h = sc.scrutiny * (((scenarioKey === 'coercion' || scenarioKey === 'forensic') && sc.eventDay && d >= sc.eventDay) ? 0.02 : 0.0016);
    } else {
      h = sc.scrutiny * (Math.pow(1 - believability, 2) * 0.03 + leakToday * 0.006 + (pol.cover ? 0.0012 : 0));
    }
    if (sc.eventDay && d === sc.eventDay) {
      h += pol.decoy ? (1 - believability) * (scenarioKey === 'forensic' ? 0.7 : 0.45)
                     : (scenarioKey === 'forensic' ? 2.2 : 1.6); // nothing to present at all
      if (pol.decoy) decoyPresented += 12; // the decoy is shown, in full
    }
    if (scenarioKey === 'forensic' && sc.eventDay && d > sc.eventDay) h *= 2;
    hazard += h;

    series.push({
      day: d, believability, detection: 1 - Math.exp(-hazard),
      maintenance, realDelivered, decoyPresented,
      overhead: bytes / plainBytes, metadataLeak: leakSum / d,
      usability: Math.min(0.97, (pol.cover ? 0.72 : pol.decoy ? 0.48 : 0.05) + maintenance / DAYS * 0.35),
      lastUpkeep,
    });
  }
  const final = series[DAYS];
  return { series, final, minBelievability: pol.decoy ? minBeliev : 0 };
}

/* ---------- numbers in words ---------- */
const ONES = ['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve',
  'thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen'];
const TENS = ['','','twenty','thirty','forty','fifty','sixty','seventy','eighty','ninety'];
function words(n) {
  n = Math.round(n);
  if (n < 20) return ONES[n];
  if (n < 100) return TENS[Math.floor(n / 10)] + (n % 10 ? '-' + ONES[n % 10] : '');
  if (n < 1000) return ONES[Math.floor(n / 100)] + ' hundred' + (n % 100 ? ' and ' + words(n % 100) : '');
  return words(Math.floor(n / 1000)) + ' thousand' + (n % 1000 ? ' ' + words(n % 1000) : '');
}
function pctWords(x) { return words(Math.round(x * 100)) + ' in a hundred'; }
function ratioWords(x) {
  const whole = Math.floor(x), tenth = Math.round((x - whole) * 10);
  return words(whole) + (tenth ? ' point ' + words(tenth) : '') + ' times';
}

/* ---------- DOM ---------- */
const $ = (s) => document.querySelector(s);
const els = {
  day: $('#day'), dayOut: $('#day-out'), play: $('#play'),
  maintain: $('#maintain'), duress: $('#duress'),
  scenarioNote: $('#scenario-note'), badge: $('#view-badge'),
  decoyFiles: $('#decoy-files'), realFiles: $('#real-files'),
  decoyNote: $('#decoy-note'), realNote: $('#real-note'),
  layerDecoy: $('#layer-decoy'), layerReal: $('#layer-real'), layerCover: $('#layer-cover'),
  coverDots: $('#cover-dots'), crossCaption: $('#cross-caption'),
  chart: $('#chart'), chartDesc: $('#chart-desc'), chartCaption: $('#chart-caption'),
  cards: $('#cards'), countersWhen: $('#counters-when'), verdict: $('#verdict-text'),
};
const state = { policy: 'deniable', scenario: 'long_term', day: DAYS, playing: false, timer: null, sim: null };

const DECOY_FILES = [
  ['grocery-lists.txt', 'edited'], ['holiday-photos (214)', 'added'], ['recipes/', 'edited'],
  ['budget-2026.ods', 'edited'], ['messages — family chat', 'active'],
];
const REAL_FILES = [
  ['private-notes.txt', 'edited'], ['documents/', 'added'], ['messages — real contacts', 'active'],
  ['keys-backup (toy)', 'sealed'],
];
function ago(day, last) {
  const gap = Math.max(0, day - last);
  if (gap === 0) return 'today';
  if (gap === 1) return 'yesterday';
  return words(gap) + ' days ago';
}
function fileRows(files, day, lastUpkeep, fresh) {
  return files.map(([name, verb], i) => {
    const when = fresh ? ago(day, Math.max(0, day - i * 2)) : ago(day, Math.max(0, lastUpkeep - i * 9));
    return `<li><span>${name}</span><time>${verb} ${when}</time></li>`;
  }).join('');
}

/* ---------- chart (inline SVG, no external resources) ---------- */
function pathFor(series, key, W, H, pad) {
  return series.map((p, i) => {
    const x = pad + (p.day / DAYS) * (W - pad * 2);
    const y = pad + (1 - p[key]) * (H - pad * 2);
    return (i === 0 ? 'M' : 'L') + x.toFixed(1) + ' ' + y.toFixed(1);
  }).join(' ');
}
function drawChart(sim) {
  const W = 640, H = 320, pad = 38;
  const sc = SCENARIOS[state.scenario];
  const pol = POLICIES[state.policy];
  const x = (d) => pad + (d / DAYS) * (W - pad * 2);
  const y = (v) => pad + (1 - v) * (H - pad * 2);
  const cur = sim.series[state.day];
  let g = '';
  for (const v of [0, 0.25, 0.5, 0.75, 1]) {
    g += `<line x1="${pad}" y1="${y(v)}" x2="${W - pad}" y2="${y(v)}" stroke="#d8cbb0" stroke-width="1"/>` +
         `<text x="${pad - 6}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="#6b5f4c">${v}</text>`;
  }
  for (const d of [0, 45, 90, 135, 180]) {
    g += `<text x="${x(d)}" y="${H - 10}" text-anchor="middle" font-size="11" fill="#6b5f4c">day ${d}</text>`;
  }
  g += `<line x1="${pad}" y1="${y(0.5)}" x2="${W - pad}" y2="${y(0.5)}" stroke="#6b5f4c" stroke-dasharray="5 5"/>`;
  if (sc.eventDay) {
    g += `<line x1="${x(sc.eventDay)}" y1="${pad}" x2="${x(sc.eventDay)}" y2="${H - pad}" stroke="#a83a2c" stroke-dasharray="2 4"/>` +
         `<text x="${x(sc.eventDay) + 5}" y="${pad + 12}" font-size="11" fill="#a83a2c">${state.scenario === 'forensic' ? 'device imaged' : 'key demanded'}</text>`;
  }
  /* full run faint, elapsed bold */
  g += `<path d="${pathFor(sim.series, 'detection', W, H, pad)}" fill="none" stroke="#a83a2c" stroke-width="2" opacity="0.25"/>`;
  g += `<path d="${pathFor(sim.series.slice(0, state.day + 1), 'detection', W, H, pad)}" fill="none" stroke="#a83a2c" stroke-width="2.5"/>`;
  if (pol.decoy) {
    g += `<path d="${pathFor(sim.series, 'believability', W, H, pad)}" fill="none" stroke="#b97a1e" stroke-width="2" opacity="0.25"/>`;
    g += `<path d="${pathFor(sim.series.slice(0, state.day + 1), 'believability', W, H, pad)}" fill="none" stroke="#b97a1e" stroke-width="2.5"/>`;
    g += `<circle cx="${x(state.day)}" cy="${y(cur.believability)}" r="5" fill="#b97a1e"/>`;
  } else {
    g += `<text x="${x(90)}" y="${y(0.08)}" text-anchor="middle" font-size="13" fill="#6b5f4c">no decoy — believability does not apply</text>`;
  }
  g += `<circle cx="${x(state.day)}" cy="${y(cur.detection)}" r="5" fill="#a83a2c"/>`;
  g += `<line x1="${x(state.day)}" y1="${pad}" x2="${x(state.day)}" y2="${H - pad}" stroke="#221d16" stroke-width="1" opacity="0.35"/>`;
  els.chart.innerHTML = g;
  els.chartDesc.textContent = pol.decoy
    ? `Believability ends at ${pctWords(sim.final.believability)}, lowest ${pctWords(sim.minBelievability)}. ` +
      `Detection probability ends at ${pctWords(sim.final.detection)}.`
    : `No decoy. Detection probability ends at ${pctWords(sim.final.detection)}.`;
  els.chartCaption.textContent = pol.decoy
    ? `By day ${words(DAYS)} believability is ${pctWords(sim.final.believability)} (lowest ${pctWords(sim.minBelievability)}) ` +
      `while detection has accumulated to ${pctWords(sim.final.detection)}. The faint lines are the full run; bold is up to the selected day.`
    : `Plain end-to-end encryption has nothing to present and nothing to maintain. Detection here means an observer ` +
      `concluding real content exists beyond what was shown — ending at ${pctWords(sim.final.detection)} in this scenario.`;
}

/* ---------- render ---------- */
function render() {
  const sim = simulate(state.policy, state.scenario, els.maintain.checked);
  state.sim = sim;
  const pol = POLICIES[state.policy];
  const sc = SCENARIOS[state.scenario];
  const cur = sim.series[state.day];
  const duress = els.duress.checked;

  els.dayOut.textContent = state.day;
  els.scenarioNote.textContent = sc.note;

  /* cross-section */
  els.layerCover.hidden = !pol.cover;
  els.layerDecoy.style.display = pol.decoy ? '' : 'none';
  els.layerReal.classList.toggle('masked', duress && pol.decoy);
  els.layerReal.querySelector('.layer-tag').firstChild.textContent =
    duress && pol.decoy ? 'Free space (as presented) ' : (pol.decoy ? 'Real volume ' : 'The only volume ');
  els.layerReal.querySelector('.layer-tag span').textContent =
    duress && pol.decoy ? 'nothing to see, in the model' : 'true key';
  els.badge.textContent = !pol.decoy
    ? (duress ? 'Duress key — nothing to present' : 'Single volume — no decoy')
    : duress ? 'Duress-key view — decoy only' : 'Researcher view — both layers';
  if (pol.decoy) {
    els.decoyFiles.innerHTML = fileRows(DECOY_FILES, state.day, cur.lastUpkeep || 0, false);
    const stale = state.day - (cur.lastUpkeep || 0);
    els.decoyNote.textContent = stale <= 3
      ? `Lived in recently — believability ${pctWords(cur.believability)}. Keeping it that way is the maintenance cost below.`
      : `Not touched for ${words(stale)} days. Timestamps age, habits freeze — believability is down to ${pctWords(cur.believability)}.`;
  }
  els.realFiles.innerHTML = fileRows(REAL_FILES, state.day, state.day, true);
  els.realNote.textContent = pol.decoy
    ? 'The volume the true key opens. In the model it hides in the container\u2019s free space; in practice, wear and metadata argue otherwise.'
    : 'Plain end-to-end encryption: one volume, honestly labelled. Nothing to maintain, nothing to present under duress.';
  if (pol.cover) {
    els.coverDots.innerHTML = Array.from({ length: 42 }, (_, i) =>
      `<i class="${TRACE[i % DAYS].realMsgs > 6 ? 'real' : ''}"></i>`).join('');
  }
  els.crossCaption.textContent = !pol.decoy
    ? (duress
        ? 'The duress key opens the same single volume. That honesty is the baseline every deniable scheme must beat — and often does not.'
        : 'One volume, no second life to maintain. Switch to a deniable policy to see the layers the model adds.')
    : duress
      ? 'This is all the duress key reveals in the model: a plausible, ordinary volume, with the real layer indistinguishable from free space. Whether a forensic analyst, or simply time, agrees is what the curve is about.'
      : 'Researcher view: both layers at once, which no key ever shows. Turn on the duress key to see the presented story.';

  drawChart(sim);

  /* counters in words */
  els.countersWhen.textContent = `— at day ${words(state.day)}, ${pol.label.toLowerCase()}, ${sc.label.toLowerCase()}`;
  const cards = [
    ['Real messages delivered', words(cur.realDelivered), `${cur.realDelivered} messages — identical demand for every policy`, ''],
    ['Decoy items presented', pol.decoy ? words(cur.decoyPresented) : 'none', pol.decoy ? `${cur.decoyPresented} decoy items lived or shown` : 'no decoy exists to present', pol.decoy ? '' : 'bad'],
    ['Maintenance actions', pol.decoy ? words(cur.maintenance) : 'none', pol.decoy ? `${cur.maintenance} upkeep sessions so far` : 'nothing to keep believable', cur.maintenance > 25 ? 'bad' : ''],
    ['Overhead vs plain', ratioWords(cur.overhead), `${cur.overhead.toFixed(2)}× the bytes of plain E2E`, cur.overhead > 3 ? 'bad' : cur.overhead > 1.4 ? '' : 'good'],
    ['Decoy believability', pol.decoy ? pctWords(cur.believability) : 'not applicable',
      pol.decoy ? `final ${pctWords(sim.final.believability)}, lowest ${pctWords(sim.minBelievability)}` : 'no decoy, no story to keep',
      pol.decoy && cur.believability < 0.5 ? 'bad' : 'good'],
    ['Detection probability', pctWords(cur.detection), `ends at ${pctWords(sim.final.detection)} by day ${words(DAYS)}`,
      cur.detection > 0.5 ? 'bad' : cur.detection > 0.25 ? '' : 'good'],
    ['Metadata leak', pctWords(cur.metadataLeak), pol.cover ? 'cover traffic blurs timing, never erases it' : 'a decoy volume does not hide metadata',
      cur.metadataLeak > 0.5 ? 'bad' : ''],
    ['Usability cost', pctWords(cur.usability), pol.decoy ? 'the second digital life, priced in effort' : 'ordinary messaging effort',
      cur.usability > 0.6 ? 'bad' : cur.usability > 0.35 ? '' : 'good'],
  ];
  els.cards.innerHTML = cards.map(([label, value, sub, cls]) =>
    `<div class="card ${cls}"><div class="label">${label}</div><div class="value">${value}</div><div class="words">${sub}</div></div>`).join('');

  /* verdict — honest, including losses */
  const f = sim.final;
  let v;
  if (!pol.decoy) {
    v = state.scenario === 'casual'
      ? `Plain wins here, and it is not close: the baseline bytes and nothing more, no maintenance, nothing to keep believable. Deniability machinery would be pure cost in a casual scenario.`
      : `Plain has nothing to present, so in a ${sc.label.toLowerCase()} scenario detection ends at ${pctWords(f.detection)}. That is the gap deniable schemes try to fill — check whether they actually do, and at what price.`;
  } else if (!els.maintain.checked) {
    v = `Unmaintained, the decoy is a stage set: believability falls to ${pctWords(f.believability)} and detection reaches ${pctWords(f.detection)}, while overhead is still ${ratioWords(f.overhead)} the bytes. The volume exists; the life inside it does not.`;
  } else if (f.believability < 0.5) {
    v = `Even maintained — ${words(f.maintenance)} upkeep actions — believability ends at ${pctWords(f.believability)}, below the coin-flip line, with detection at ${pctWords(f.detection)} and overhead at ${ratioWords(f.overhead)} the bytes. Time and fatigue beat the decoy in this scenario. That loss is the finding.`;
  } else if (f.detection > 0.6) {
    v = `Believability on paper is ${pctWords(f.believability)}, yet detection still ends at ${pctWords(f.detection)}: scrutiny, metadata leak at ${pctWords(f.metadataLeak)}, and behavioural mismatch argue louder than the decoy's contents. After ${words(f.maintenance)} maintenance actions and ${ratioWords(f.overhead)} the bytes, that is the honest result in a ${sc.label.toLowerCase()} scenario.`;
  } else if (pol.cover) {
    v = `The mirage cuts metadata leak to ${pctWords(f.metadataLeak)} and believability holds at ${pctWords(f.believability)} — for ${ratioWords(f.overhead)} the bytes, ${words(f.maintenance)} maintenance actions, and a usability cost of ${pctWords(f.usability)}. Detection still ends at ${pctWords(f.detection)}. Better on one axis, expensive on all the others.`;
  } else {
    v = `The decoy holds up on paper — believability ${pctWords(f.believability)} — after ${words(f.maintenance)} maintenance actions and ${ratioWords(f.overhead)} the bytes, with metadata leak still at ${pctWords(f.metadataLeak)} and detection at ${pctWords(f.detection)}. The upkeep, not the cryptography, is the product.`;
  }
  els.verdict.textContent = v;
}

/* ---------- transport ---------- */
function setPlaying(on) {
  state.playing = on && !reducedMotion;
  els.play.textContent = state.playing ? '❚❚ Pause' : '▶ Play days';
  els.play.setAttribute('aria-pressed', String(state.playing));
  clearInterval(state.timer);
  if (state.playing) {
    if (state.day >= DAYS) { state.day = 0; els.day.value = 0; }
    state.timer = setInterval(() => {
      state.day = Math.min(DAYS, state.day + 2);
      els.day.value = state.day;
      render();
      if (state.day >= DAYS) setPlaying(false);
    }, 90);
  }
}
els.play.addEventListener('click', () => {
  if (reducedMotion) { // no animation: jump in steps instead
    state.day = state.day >= DAYS ? 0 : Math.min(DAYS, state.day + 30);
    els.day.value = state.day; render(); return;
  }
  setPlaying(!state.playing);
});
els.day.addEventListener('input', () => { state.day = Number(els.day.value); render(); });
document.querySelectorAll('input[name="policy"]').forEach((r) =>
  r.addEventListener('change', () => { state.policy = r.value; render(); }));
document.querySelectorAll('input[name="scenario"]').forEach((r) =>
  r.addEventListener('change', () => { state.scenario = r.value; render(); }));
els.maintain.addEventListener('change', render);
els.duress.addEventListener('change', render);
document.addEventListener('keydown', (e) => {
  if (e.target.matches('input, textarea, select') && e.target.type !== 'range' && e.target.type !== 'checkbox' && e.target.type !== 'radio') return;
  if (e.key === 'd' || e.key === 'D') { els.duress.checked = !els.duress.checked; render(); }
  if (e.key === 'p' || e.key === 'P') { els.play.click(); }
});

/* ---------- boot (loading state first) ---------- */
requestAnimationFrame(() => {
  render();
  setTimeout(() => document.getElementById('loading').classList.add('done'), reducedMotion ? 0 : 350);
});
