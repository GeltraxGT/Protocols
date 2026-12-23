/* Prism Protocol demo — labelled in-browser simulation.
   Models counts only: k of n shares reconstruct, fewer than k reveal
   nothing. No real message is split and nothing leaves the page. */
(function () {
  'use strict';

  var COLOURS = [
    '#d96c4f', '#e8873a', '#d9a441', '#a8a04a', '#7fb069',
    '#3f8f6f', '#2f7f8f', '#3a6ea5', '#7d8aa0'
  ];

  var els = {};
  ['scene', 'loading', 'k', 'n', 'dropped', 'compromised',
   'k-value', 'n-value', 'dropped-value', 'compromised-value',
   'n-min-label', 'dropped-max-label', 'compromised-max-label',
   'counter-arrived', 'counter-arrived-detail',
   'counter-reconstructed', 'counter-reconstructed-detail',
   'counter-attacker', 'counter-attacker-detail',
   'counter-learns', 'counter-learns-detail',
   'verdict', 'motion-toggle'].forEach(function (id) {
    els[id] = document.getElementById(id);
  });

  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  var paused = false;
  var packets = [];      // {el, laneY, dropped, phase}
  var state = { k: 3, n: 5, dropped: 0, compromised: 0 };
  var rafId = null;
  var startTime = null;

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function plural(count, word) {
    return count + ' ' + word + (count === 1 ? '' : 's');
  }

  /* Read the sliders, enforce k <= n and dropped/compromised <= n,
     and write the enforced values back so the UI never lies. */
  function readState() {
    var k = clamp(parseInt(els.k.value, 10) || 3, 2, 5);
    var n = clamp(parseInt(els.n.value, 10) || k, k, 9);
    var dropped = clamp(parseInt(els.dropped.value, 10) || 0, 0, n);
    var compromised = clamp(parseInt(els.compromised.value, 10) || 0, 0, n);
    state = { k: k, n: n, dropped: dropped, compromised: compromised };

    els.k.value = k;
    els.n.min = k; els.n.value = n;
    els.dropped.max = n; els.dropped.value = dropped;
    els.compromised.max = n; els.compromised.value = compromised;

    els['k-value'].textContent = k;
    els['n-value'].textContent = n;
    els['dropped-value'].textContent = dropped;
    els['compromised-value'].textContent = compromised;
    els['n-min-label'].textContent = k;
    els['dropped-max-label'].textContent = n;
    els['compromised-max-label'].textContent = n;
    return state;
  }

  /* Channel i (1-based): compromised channels are read from the top,
     dropped channels fail from the bottom. A channel can be both —
     read by the attacker yet never delivered. */
  function channelStatus(i, s) {
    return {
      read: i <= s.compromised,
      dropped: i > s.n - s.dropped
    };
  }

  function laneY(i, n) {
    if (n === 1) return 260;
    var top = 84, bottom = 436;
    return top + (bottom - top) * (i - 1) / (n - 1);
  }

  function esc(text) { return String(text); }

  function renderScene(s) {
    var parts = [];
    var i, y, colour, st;

    /* backdrop grid, faint bench rulings */
    for (i = 0; i <= 8; i++) {
      var gx = 60 + i * 105;
      parts.push('<line x1="' + gx + '" y1="36" x2="' + gx + '" y2="484" stroke="#1e242a" stroke-width="1"/>');
    }

    /* channel lanes first, so boxes sit on top */
    for (i = 1; i <= s.n; i++) {
      y = laneY(i, s.n);
      colour = COLOURS[(i - 1) % COLOURS.length];
      st = channelStatus(i, s);
      var laneOpacity = st.dropped ? 0.35 : 0.95;
      var dash = st.dropped ? ' stroke-dasharray="7 7"' : '';

      /* fan beam: prism exit -> lane start */
      parts.push('<line x1="338" y1="260" x2="472" y2="' + y + '" stroke="' + colour +
        '" stroke-width="3" opacity="' + (st.dropped ? 0.3 : 0.85) + '"' + dash + '/>');
      /* lane track */
      parts.push('<line x1="472" y1="' + y + '" x2="796" y2="' + y + '" stroke="' + colour +
        '" stroke-width="2.5" opacity="' + laneOpacity + '"' + dash + '/>');
      /* converge: lane end -> receiver (only shares that arrive) */
      if (!st.dropped) {
        parts.push('<line x1="796" y1="' + y + '" x2="838" y2="260" stroke="' + colour +
          '" stroke-width="2" opacity="0.55"/>');
      }
      /* share label */
      parts.push('<text x="480" y="' + (y - 9) + '" fill="#a8a294" font-size="12.5" ' +
        'font-family="inherit">Share ' + i + '</text>');

      /* status tags, in words, at the right end of the lane */
      var tags = [];
      if (st.dropped) tags.push('✕ DROPPED');
      if (st.read) tags.push('READ');
      if (!st.dropped && !st.read) tags.push('✓ ARRIVES');
      if (!st.dropped && st.read) tags.push('✓ ARRIVES');
      var tagText = tags.join(' · ');
      var tagColour = st.dropped ? '#d96c4f' : (st.read ? '#d9a441' : '#7fb069');
      parts.push('<text x="790" y="' + (y - 9) + '" fill="' + tagColour + '" font-size="12" ' +
        'font-weight="700" letter-spacing="1" text-anchor="end" font-family="inherit">' +
        esc(tagText) + '</text>');

      /* attacker tap tick on read channels */
      if (st.read) {
        parts.push('<line x1="634" y1="' + y + '" x2="634" y2="' + (y + 16) +
          '" stroke="#d9a441" stroke-width="2"/>');
        parts.push('<circle cx="634" cy="' + (y + 20) + '" r="3.5" fill="none" stroke="#d9a441" stroke-width="2"/>');
      }
      /* dropped marker where the packet dies */
      if (st.dropped) {
        parts.push('<g stroke="#d96c4f" stroke-width="2.5" stroke-linecap="round">' +
          '<line x1="612" y1="' + (y - 7) + '" x2="626" y2="' + (y + 7) + '"/>' +
          '<line x1="626" y1="' + (y - 7) + '" x2="612" y2="' + (y + 7) + '"/></g>');
      }
      /* travelling packet */
      parts.push('<circle class="packet" data-lane="' + i + '" cx="472" cy="' + y +
        '" r="6" fill="' + colour + '" stroke="#101417" stroke-width="1.5" opacity="' +
        (st.dropped ? 0.55 : 1) + '"/>');
    }

    /* white beam: sender -> prism */
    parts.push('<line x1="148" y1="260" x2="274" y2="260" stroke="#ece7dc" stroke-width="7" stroke-linecap="round" opacity="0.28"/>');
    parts.push('<line x1="148" y1="260" x2="274" y2="260" stroke="#f5f1e6" stroke-width="3" stroke-linecap="round"/>');
    parts.push('<text x="150" y="238" fill="#a8a294" font-size="12.5" font-family="inherit">message</text>');

    /* prism */
    parts.push('<polygon points="300,148 384,372 216,372" fill="#1c2227" fill-opacity="0.72" stroke="#8a94a0" stroke-width="2" stroke-linejoin="round"/>');
    parts.push('<line x1="300" y1="148" x2="300" y2="372" stroke="#2b333a" stroke-width="1"/>');
    parts.push('<text x="300" y="402" fill="#a8a294" font-size="12.5" text-anchor="middle" font-family="inherit">prism — split k-of-n</text>');

    /* sender and receiver boxes */
    parts.push(box(36, 214, 112, 92, 'SENDER', 'one message'));
    var arrived = s.n - s.dropped;
    var rebuilt = arrived >= s.k;
    parts.push(box(838, 214, 104, 92, 'RECEIVER',
      rebuilt ? 'reconstructed' : 'cannot rebuild'));
    parts.push('<text x="890" y="330" fill="' + (rebuilt ? '#7fb069' : '#d96c4f') +
      '" font-size="13" font-weight="700" text-anchor="middle" font-family="inherit">' +
      (rebuilt ? '✓ YES' : '✕ NO') + '</text>');

    /* attacker note, only when someone is reading */
    if (s.compromised > 0) {
      var compromised = s.compromised >= s.k;
      parts.push('<text x="634" y="500" fill="' + (compromised ? '#d96c4f' : '#d9a441') +
        '" font-size="13" font-weight="700" text-anchor="middle" font-family="inherit">' +
        'attacker reads ' + plural(s.compromised, 'share') +
        (compromised ? ' — enough to reconstruct' : ' — below k, learns nothing') +
        '</text>');
    }

    els.scene.innerHTML = parts.join('');

    packets = [];
    var nodes = els.scene.querySelectorAll('.packet');
    for (i = 0; i < nodes.length; i++) {
      var lane = parseInt(nodes[i].getAttribute('data-lane'), 10);
      packets.push({
        el: nodes[i],
        y: laneY(lane, s.n),
        dropped: channelStatus(lane, s).dropped,
        phase: (lane - 1) * 0.13
      });
    }
    positionPackets(0);
  }

  function box(x, y, w, h, title, sub) {
    return '<g>' +
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h +
      '" rx="10" fill="#1c2227" stroke="#2b333a" stroke-width="1.5"/>' +
      '<text x="' + (x + w / 2) + '" y="' + (y + 40) + '" fill="#ece7dc" font-size="14" ' +
      'font-weight="700" letter-spacing="1.5" text-anchor="middle" font-family="inherit">' + title + '</text>' +
      '<text x="' + (x + w / 2) + '" y="' + (y + 62) + '" fill="#a8a294" font-size="12" ' +
      'text-anchor="middle" font-family="inherit">' + sub + '</text></g>';
  }

  /* Packets travel the lane; dropped packets stop at the ✕. */
  function positionPackets(t) {
    var still = paused || reducedMotion.matches;
    packets.forEach(function (p) {
      var progress = still ? 0.55 : ((t / 2600 + p.phase) % 1);
      var endX = p.dropped ? 604 : 796;
      var x = 472 + (endX - 472) * progress;
      p.el.setAttribute('cx', x.toFixed(1));
      p.el.setAttribute('cy', p.y);
    });
  }

  function animate(now) {
    if (startTime === null) startTime = now;
    positionPackets(now - startTime);
    rafId = window.requestAnimationFrame(animate);
  }

  function startMotion() {
    if (rafId !== null) return;
    if (paused || reducedMotion.matches) { positionPackets(0); return; }
    startTime = null;
    rafId = window.requestAnimationFrame(animate);
  }

  function stopMotion() {
    if (rafId !== null) window.cancelAnimationFrame(rafId);
    rafId = null;
    positionPackets(0);
  }

  function renderCounters(s) {
    var arrived = s.n - s.dropped;
    var rebuilt = arrived >= s.k;
    var attackerHas = s.compromised;
    var compromised = attackerHas >= s.k;
    var spare = arrived - s.k;

    els['counter-arrived'].textContent =
      arrived + ' of ' + s.n + ' arrived';
    els['counter-arrived-detail'].textContent =
      plural(s.k, 'share') + ' needed · ' + plural(s.dropped, 'channel') + ' dropped';

    els['counter-reconstructed'].innerHTML =
      '<span class="pill ' + (rebuilt ? 'is-good' : 'is-bad') + '">' +
      (rebuilt ? 'YES' : 'NO') + '</span>' +
      (rebuilt ? 'Reconstructed' : 'Not reconstructed');
    els['counter-reconstructed-detail'].textContent = rebuilt
      ? (spare > 0
          ? 'Could lose ' + plural(spare, 'more share') + ' and still rebuild.'
          : 'Exactly at the threshold — one more drop breaks it.')
      : 'Short by ' + plural(s.k - arrived, 'share') + '. No partial message exists.';

    els['counter-attacker'].textContent =
      attackerHas + ' of ' + s.k + ' needed';
    els['counter-attacker-detail'].textContent =
      plural(s.compromised, 'channel') + ' read by the attacker';

    els['counter-learns'].innerHTML = compromised
      ? '<span class="pill is-bad">COMPROMISED</span>Can reconstruct'
      : '<span class="pill is-good">SAFE</span>Learns nothing';
    els['counter-learns-detail'].textContent = compromised
      ? 'The attacker holds k shares and rebuilds the whole message.'
      : 'Below k shares, every message remains equally possible.';

    var verdict =
      'With k = ' + s.k + ' and n = ' + s.n + ': ' + arrived + ' of ' + s.n +
      ' shares arrive, so the receiver ' +
      (rebuilt ? 'reconstructs the message' : 'cannot reconstruct the message') +
      '. The attacker holds ' + plural(attackerHas, 'share') + ' of the ' +
      s.k + ' needed, so the attacker ' +
      (compromised ? 'can also reconstruct it — compromised.'
                   : 'learns nothing about it.');
    els.verdict.textContent = verdict;

    els.scene.setAttribute('aria-label',
      'Diagram: a white beam from the sender enters a prism and splits into ' +
      s.n + ' coloured shares on separate channels. ' + verdict);
  }

  function update() {
    var s = readState();
    renderScene(s);
    renderCounters(s);
  }

  var PRESETS = {
    clean:     { k: 3, n: 5, dropped: 0, compromised: 0 },
    lossy:     { k: 3, n: 5, dropped: 2, compromised: 0 },
    outage:    { k: 3, n: 5, dropped: 3, compromised: 0 },
    watched:   { k: 3, n: 5, dropped: 0, compromised: 2 },
    colluding: { k: 3, n: 5, dropped: 0, compromised: 3 }
  };

  function applyPreset(name) {
    var p = PRESETS[name];
    if (!p) return;
    els.k.value = p.k;
    els.n.value = p.n;
    els.dropped.value = p.dropped;
    els.compromised.value = p.compromised;
    update();
  }

  ['k', 'n', 'dropped', 'compromised'].forEach(function (id) {
    els[id].addEventListener('input', update);
    els[id].addEventListener('change', update);
  });

  var presetButtons = document.querySelectorAll('[data-preset]');
  Array.prototype.forEach.call(presetButtons, function (button) {
    button.addEventListener('click', function () {
      applyPreset(button.getAttribute('data-preset'));
    });
  });

  els['motion-toggle'].addEventListener('click', function () {
    paused = !paused;
    els['motion-toggle'].setAttribute('aria-pressed', String(paused));
    els['motion-toggle'].textContent = paused ? 'Resume motion' : 'Pause motion';
    if (paused) stopMotion(); else startMotion();
  });

  if (typeof reducedMotion.addEventListener === 'function') {
    reducedMotion.addEventListener('change', function () {
      if (reducedMotion.matches) stopMotion(); else startMotion();
    });
  }

  update();
  els.loading.hidden = true;
  startMotion();
})();
