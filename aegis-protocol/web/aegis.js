"use strict";
/* Aegis Protocol demo — labelled in-browser simulation.
   RESEARCH TOY: not cryptography. Suite sizes are modelled from public
   known figures (X25519 share 32B; ML-KEM-768 ek 1184B / ct 1088B;
   ML-KEM-1024 ek 1568B / ct 1568B; ML-DSA-65 sig 3309B / pk 1952B;
   Ed25519 sig 64B / pk 32B), using the same accounting as aegis/core.py:
   client keyshare + server keyshare + signature + certificate public key,
   excluding record framing. No real keys,
   no real handshake, nothing leaves the browser. */


var SUITES = [
  { id: "aegis-hybrid-1024", label: "aegis-hybrid-1024", kem: "X25519 + ML-KEM-1024",
    sig: "ML-DSA-65", strength: 5, pq: true, hybrid: true,
    client: 32 + 1568, server: 32 + 1568 + 3309 + 1952,
    note: "strongest hybrid (modelled)" },
  { id: "aegis-hybrid-768", label: "aegis-hybrid-768", kem: "X25519 + ML-KEM-768",
    sig: "ML-DSA-65", strength: 4, pq: true, hybrid: true,
    client: 32 + 1184, server: 32 + 1088 + 3309 + 1952,
    note: "hybrid classical + post-quantum (modelled)" },
  { id: "aegis-pq-only-768", label: "aegis-pq-only-768", kem: "ML-KEM-768 only",
    sig: "ML-DSA-65", strength: 3, pq: true, hybrid: false,
    client: 1184, server: 1088 + 3309 + 1952,
    note: "post-quantum only; breaks classical interop (modelled)" },
  { id: "tls13-x25519", label: "tls13-x25519", kem: "X25519 only",
    sig: "Ed25519", strength: 2, pq: false, hybrid: false,
    client: 32, server: 32 + 64 + 32,
    note: "classical baseline model; not quantum-resistant" },
  { id: "aegis-legacy-rsa", label: "aegis-legacy-rsa", kem: "RSA-2048 (legacy)",
    sig: "RSA-2048", strength: 1, pq: false, hybrid: false,
    client: 256, server: 0 + 256 + 294,
    note: "weak legacy suite, kept only for downgrade demos (modelled)" }
];

var ROTATION = ["aegis-hybrid-768", "aegis-hybrid-1024", "aegis-pq-only-768"];
var POLICIES = {
  prefer_strongest: { label: "prefer_strongest", floor: 2, pick: "strongest" },
  prefer_hybrid:    { label: "prefer_hybrid",    floor: 3, pick: "hybrid" },
  pq_required:      { label: "pq_required",      floor: 3, pick: "strongest" },
  interop:          { label: "interop",          floor: 1, pick: "strongest" }
};

function suiteById(id) {
  for (var i = 0; i < SUITES.length; i++) if (SUITES[i].id === id) return SUITES[i];
  return null;
}
function preferredForEpoch(epoch) {
  return ROTATION[((epoch % ROTATION.length) + ROTATION.length) % ROTATION.length];
}

/* Pure negotiation model. Returns {ok, suite, reason, steps[]}.
   opts: {policy, attacker, binding, clientEpoch, serverEpoch} */
function negotiate(opts) {
  var policy = POLICIES[opts.policy] || POLICIES.prefer_hybrid;
  var steps = [];
  var offered = SUITES.map(function (s) { return s.id; });
  steps.push("Client offers " + offered.length + " suites (epoch " + opts.clientEpoch +
             ", preferred " + preferredForEpoch(opts.clientEpoch) + ").");

  var seenByServer = offered.slice();
  var stripped = [];
  if (opts.attacker) {
    seenByServer = offered.filter(function (id) { return suiteById(id).strength <= 2; });
    stripped = offered.filter(function (id) { return suiteById(id).strength > 2; });
    steps.push("Attacker strips " + stripped.length + " strong suites in transit: " +
               stripped.join(", ") + ". Server sees only " + seenByServer.join(", ") + ".");
  }

  if (Math.abs(opts.clientEpoch - opts.serverEpoch) > 1) {
    steps.push("Epoch skew " + opts.clientEpoch + " vs " + opts.serverEpoch +
               " exceeds the one-epoch overlap window.");
    return { ok: false, suite: null, downgrade: false,
             reason: "REFUSED — epoch skew too large (crypto-agility overlap window exceeded).",
             steps: steps };
  }
  if (opts.clientEpoch !== opts.serverEpoch) {
    steps.push("Adjacent epochs " + opts.clientEpoch + "/" + opts.serverEpoch +
               " — inside the overlap window, negotiation proceeds.");
  }

  if (opts.attacker && stripped.length && opts.binding) {
    steps.push("Transcript binding: client's hash of what it sent ≠ server's hash " +
               "of what it received — the stripping is visible before any suite is accepted.");
    return { ok: false, suite: null, downgrade: true,
             reason: "DETECTED AND REFUSED — transcript mismatch exposes the stripped " +
                     "suites (" + stripped.join(", ") + "); handshake aborted, no weak " +
                     "connection made.",
             steps: steps };
  }
  if (opts.attacker && !opts.binding) {
    steps.push("Ablation: transcript binding and policy-floor enforcement are OFF — " +
               "neither peer can tell the offer was edited, and nothing refuses a weak suite.");
  }

  var floor = opts.binding ? policy.floor : 1;
  var candidates = seenByServer.map(suiteById).filter(function (s) {
    return s.strength >= floor;
  });
  if (policy.pick === "hybrid") {
    var hybrids = candidates.filter(function (s) { return s.hybrid; });
    if (hybrids.length) candidates = hybrids;
  }
  candidates.sort(function (a, b) { return b.strength - a.strength; });
  var chosen = candidates[0] || null;

  if (!chosen) {
    steps.push("No suite the server can see meets the " + policy.label +
               " policy floor (strength ≥ " + policy.floor + ").");
    return { ok: false, suite: null, downgrade: !!opts.attacker,
             reason: "REFUSED — nothing at or above the " + policy.label +
                     " policy floor. No silent fall-back.",
             steps: steps };
  }

  steps.push("Server selects " + chosen.id + " (strength " + chosen.strength + ").");

  if (opts.attacker && stripped.length) {
    return { ok: true, suite: chosen, downgrade: true,
             reason: "DOWNGRADE SUCCEEDED (ablation) — with binding off, the attacker forced " +
                     chosen.id + ". This is the failure the shield exists to prevent.",
             steps: steps };
  }

  return { ok: true, suite: chosen, downgrade: false,
           reason: "CONNECTED — negotiated " + chosen.id + " under " + policy.label +
                   " (modelled handshake " + (chosen.client + chosen.server) + " bytes).",
           steps: steps };
}

/* ---------- UI wiring (browser only) ---------- */
if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", function () {
    var $ = function (id) { return document.getElementById(id); };
    var counters = { total: 0, connected: 0, refused: 0, downgraded: 0 };
    var reduced = window.matchMedia("(prefers-reduced-motion: reduce)");

    function fmt(n) { return n.toLocaleString("en-US"); }

    function renderSuites(listEl, seenIds, chosenId, strippedIds) {
      listEl.innerHTML = "";
      SUITES.forEach(function (s) {
        var li = document.createElement("li");
        var state = "offered";
        if (strippedIds && strippedIds.indexOf(s.id) >= 0) state = "stripped by attacker";
        else if (seenIds && seenIds.indexOf(s.id) < 0) state = "not seen";
        if (chosenId === s.id) state = "selected";
        li.className = "suite" + (state === "selected" ? " chosen" : "") +
                       (state === "stripped by attacker" ? " stripped" : "");
        li.innerHTML = "<strong></strong> <span class='state'></span><br>" +
                       "<span class='meta'></span>";
        li.querySelector("strong").textContent = s.label;
        li.querySelector(".state").textContent = "— " + state;
        li.querySelector(".meta").textContent =
          s.kem + " · " + s.sig + " · strength " + s.strength + "/5 · " +
          (s.pq ? "quantum-resistant (model)" : "not quantum-resistant") + " · " + s.note;
        listEl.appendChild(li);
      });
    }

    function renderBars(chosenId) {
      var wrap = $("bars"); wrap.innerHTML = "";
      var max = Math.max.apply(null, SUITES.map(function (s) { return s.client + s.server; }));
      SUITES.forEach(function (s) {
        var total = s.client + s.server;
        var row = document.createElement("div");
        row.className = "bar-row" + (chosenId === s.id ? " chosen" : "");
        var pct = Math.max(2, Math.round(100 * total / max));
        row.innerHTML =
          "<span class='bar-label'></span>" +
          "<span class='bar-track'><span class='bar-fill' style='width:" + pct + "%'></span></span>" +
          "<span class='bar-value'></span>";
        row.querySelector(".bar-label").textContent = s.label;
        row.querySelector(".bar-value").textContent =
          fmt(total) + " modelled bytes (client " + fmt(s.client) +
          " + server " + fmt(s.server) + ")" + (chosenId === s.id ? " — selected" : "");
        wrap.appendChild(row);
      });
    }

    function renderCounters() {
      $("counters").textContent =
        "Handshakes run: " + counters.total +
        " · Connected: " + counters.connected +
        " · Refused/detected: " + counters.refused +
        " · Downgrades succeeded (ablation): " + counters.downgraded;
    }

    function epochLabels() {
      $("client-epoch-out").textContent = "epoch " + $("client-epoch").value +
        " (prefers " + preferredForEpoch(+$("client-epoch").value) + ")";
      $("server-epoch-out").textContent = "epoch " + $("server-epoch").value +
        " (prefers " + preferredForEpoch(+$("server-epoch").value) + ")";
    }

    function run() {
      var opts = {
        policy: $("policy").value,
        attacker: $("attacker").checked,
        binding: !$("ablation").checked,
        clientEpoch: +$("client-epoch").value,
        serverEpoch: +$("server-epoch").value
      };
      var result = negotiate(opts);
      counters.total++;
      if (result.ok && result.downgrade) counters.downgraded++;
      else if (result.ok) counters.connected++;
      else counters.refused++;

      var stripped = opts.attacker
        ? SUITES.filter(function (s) { return s.strength > 2; }).map(function (s) { return s.id; })
        : [];
      var seen = SUITES.map(function (s) { return s.id; })
        .filter(function (id) { return stripped.indexOf(id) < 0; });
      renderSuites($("client-suites"), null, result.ok ? result.suite.id : null, []);
      renderSuites($("server-suites"), seen, result.ok ? result.suite.id : null, stripped);
      renderBars(result.ok && result.suite ? result.suite.id : null);
      renderCounters();

      var status = $("status");
      status.textContent = result.reason;
      status.className = "status " + (result.ok && !result.downgrade ? "ok"
                                      : result.ok ? "bad" : "refused");
      $("shield-state").textContent = result.ok && !result.downgrade
        ? "Shield: holding — strong suite negotiated."
        : result.ok ? "Shield: DOWN (ablation) — downgrade went through."
                    : "Shield: holding — attack/skew refused, no weak connection made.";

      var log = $("log"); log.innerHTML = "";
      var animate = !reduced.matches && !$("reduce-motion").checked;
      result.steps.forEach(function (step, i) {
        var li = document.createElement("li");
        li.textContent = step;
        if (animate) {
          li.className = "step-anim";
          li.style.animationDelay = (i * 350) + "ms";
        }
        log.appendChild(li);
      });
      var packet = $("packet");
      packet.className = "packet" + (animate ? " fly" : " still");
      packet.textContent = opts.attacker ? "ClientHello (edited in transit)" : "ClientHello";
      void packet.offsetWidth; // restart CSS animation
      if (animate) packet.classList.add("fly");
    }

    $("run").addEventListener("click", run);
    $("reset").addEventListener("click", function () {
      counters = { total: 0, connected: 0, refused: 0, downgraded: 0 };
      renderCounters();
      $("status").textContent = "Counters reset. Press “Run handshake” to simulate again.";
      $("status").className = "status";
      $("log").innerHTML = "";
    });
    ["client-epoch", "server-epoch"].forEach(function (id) {
      $(id).addEventListener("input", epochLabels);
    });
    if (reduced.matches) $("reduce-motion").checked = true;

    renderSuites($("client-suites"), null, null, []);
    renderSuites($("server-suites"), null, null, []);
    renderBars(null);
    renderCounters();
    epochLabels();
    $("loading").hidden = true;
    $("app").hidden = false;
    $("status").textContent = "Ready. Choose a policy, optionally arm the attacker, then run the handshake.";
  });
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { SUITES: SUITES, negotiate: negotiate, preferredForEpoch: preferredForEpoch };
}
