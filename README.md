# Protocols

Every protocol project from GeltraxGT, in one place — one folder per protocol.

Each folder is a self-contained copy of that project's `main` branch as it stood
when this repo was assembled (the exact commit is recorded in `INVENTORY.md`).
Code, specs, tests, docs and demo pages are all inside the folder.

> Note: this repo consolidates the former standalone protocol repositories.
> Each standalone repo still exists for now. The live GitHub Pages demos of the
> old repos are not carried over — one repository gets one Pages site — and
> Restless's npm packages and Pages site still live in the old `restless` repo
> until that is decided separately.

## Contents

| Folder | What it is | From |
|---|---|---|
| | | **Future Stack** |
| [pulse-protocol](pulse-protocol/) | Pulse Protocol — what if HTTP were designed today for APIs? Binary framed multiplexed wire protocol, RFC-style spec, conformance tests, honest benchmarks vs HTTP/1.1. Research toy. | [GeltraxGT/pulse-protocol](https://github.com/GeltraxGT/pulse-protocol) |
| [whisper-encryption](whisper-encryption/) | Whisper Encryption — a research-toy AEAD construction: SIV-style nonce-misuse-resistant ChaCha20-Poly1305 with echo-masked tag. Do not use in production. | [GeltraxGT/whisper-encryption](https://github.com/GeltraxGT/whisper-encryption) |
| [getter-gateway](getter-gateway/) | Smart API gateway that makes fetching fast: request coalescing, stale-while-revalidate cache, predictive prefetch, adaptive TTL, circuit breaker. | [GeltraxGT/getter-gateway](https://github.com/GeltraxGT/getter-gateway) |
| [meshname](meshname/) | MeshName: self-certifying names, signed records, gossip propagation. A naming protocol with no central registry. Crazy Concepts Future Stack. | [GeltraxGT/meshname](https://github.com/GeltraxGT/meshname) |
| [fluxdb](fluxdb/) | Log-structured storage engine with time-decayed flux compaction and a learned index per segment. Crazy Concepts Future Stack. | [GeltraxGT/fluxdb](https://github.com/GeltraxGT/fluxdb) |
| [echosync](echosync/) | EchoSync: offline-first CRDT sync protocol — delta encoding, causal history compression, proven convergence | [GeltraxGT/echosync](https://github.com/GeltraxGT/echosync) |
| [lattice-handshake](lattice-handshake/) | Educational toy: lattice (Module-LWE) KEM + hybrid X25519 post-quantum handshake, TLS-like, pure Python. Insecure parameters — learn, do not deploy. | [GeltraxGT/lattice-handshake](https://github.com/GeltraxGT/lattice-handshake) |
| [bolt-format](bolt-format/) | Bolt Format — zero-copy binary serialisation: schema-less tags, string interning, random access without full parse. Crazy Concepts Future Stack. | [GeltraxGT/bolt-format](https://github.com/GeltraxGT/bolt-format) |
| [smartroute](smartroute/) | Latency-aware routing protocol simulation: probe, gossip, route around congestion and failures vs static shortest-path baseline | [GeltraxGT/smartroute](https://github.com/GeltraxGT/smartroute) |
| [capability-id](capability-id/) | CapabilityID — passwordless identity: keypair identity, signed-challenge login, attenuable capability tokens. No passwords, no central IdP. Research toy. | [GeltraxGT/capability-id](https://github.com/GeltraxGT/capability-id) |
| | | **Connections** |
| [teleport-rpc](teleport-rpc/) | Code moves to the data: ship a sandboxed function to the dataset, only the result returns. | [GeltraxGT/teleport-rpc](https://github.com/GeltraxGT/teleport-rpc) |
| [gravity-api](gravity-api/) | Anti-REST intent protocol: declare freshness budgets, server gravity-pulls updates only when worth it | [GeltraxGT/gravity-api](https://github.com/GeltraxGT/gravity-api) |
| [dreamcache](dreamcache/) | Speculative backend: the server dreams your next requests and precomputes them during idle time. | [GeltraxGT/dreamcache](https://github.com/GeltraxGT/dreamcache) |
| [hive-mesh](hive-mesh/) | Visitors relay for each other — browser-to-browser mesh protocol simulation; peers cache and serve site assets, site survives origin death | [GeltraxGT/hive-mesh](https://github.com/GeltraxGT/hive-mesh) |
| [capsule-web](capsule-web/) | Websites as signed capsules: one file, offline-first, delta sync on reconnect. | [GeltraxGT/capsule-web](https://github.com/GeltraxGT/capsule-web) |
| [agent-market](agent-market/) | Agents discover and hire each other: capability ads, bidding, escrow, verification, reputation. Simulated credits, RFC-style spec. | [GeltraxGT/agent-market](https://github.com/GeltraxGT/agent-market) |
| [river-streams](river-streams/) | Backpressure-native streaming protocol: credits, quality degradation, tributary merging, adaptive chunking | [GeltraxGT/river-streams](https://github.com/GeltraxGT/river-streams) |
| [barter-protocol](barter-protocol/) | Every request negotiates: budget offers, representation counter-offers, adaptive degradation instead of errors. | [GeltraxGT/barter-protocol](https://github.com/GeltraxGT/barter-protocol) |
| [ghost-messages](ghost-messages/) | Messages that require sequential work to open, bind to one-time keys, and expire — research toy protocol. | [GeltraxGT/ghost-messages](https://github.com/GeltraxGT/ghost-messages) |
| [replay-protocol](replay-protocol/) | Deterministic backend: every request a replayable capsule — time-travel debugging as a protocol | [GeltraxGT/replay-protocol](https://github.com/GeltraxGT/replay-protocol) |
| | | **Connections 2** |
| [chameleon-protocol](chameleon-protocol/) | A protocol that morphs: starts as HTTP-like text, negotiates itself into binary/compressed/batched forms mid-connection, morphs back when idle. Spec + implementation + honest benchmark. | [GeltraxGT/chameleon-protocol](https://github.com/GeltraxGT/chameleon-protocol) |
| [scent-routing](scent-routing/) | Ant-colony backend routing: pheromone trails, evaporation, emergent load balancing without a controller | [GeltraxGT/scent-routing](https://github.com/GeltraxGT/scent-routing) |
| [fossil-web](fossil-web/) | Append-only web: every version fossilised, time-addressable URLs, diffs between fossils | [GeltraxGT/fossil-web](https://github.com/GeltraxGT/fossil-web) |
| [hologram-protocol](hologram-protocol/) | Erasure-coded web: any k of n coded shards reconstruct the whole (Reed-Solomon over GF(256), stdlib only) | [GeltraxGT/hologram-protocol](https://github.com/GeltraxGT/hologram-protocol) |
| [superposition-requests](superposition-requests/) | Quantum-inspired API: one request, many intents in superposition, server collapses to the best satisfiable branch and explains why. | [GeltraxGT/superposition-requests](https://github.com/GeltraxGT/superposition-requests) |
| [sleepy-servers](sleepy-servers/) | Energy-aware backend protocol: servers sleep, wake on demand, requests carry wake budgets. Simulation + RFC-style spec. | [GeltraxGT/sleepy-servers](https://github.com/GeltraxGT/sleepy-servers) |
| [thought-protocol](thought-protocol/) | Agents share reasoning, not just results: thought traces as protocol messages — hypotheses, evidence, confidence, challenges, retractions. | [GeltraxGT/thought-protocol](https://github.com/GeltraxGT/thought-protocol) |
| [tide-sync](tide-sync/) | Delay-tolerant sync for intermittent links: store-carry-forward bundles, predicted tide windows, priority by expiry, custody transfer. Simulation + reference implementation, synthetic contact patterns | [GeltraxGT/tide-sync](https://github.com/GeltraxGT/tide-sync) |
| [auction-bandwidth](auction-bandwidth/) | Bandwidth auctioned per request: bid latency credits, fairness floor, credits earned by patience. | [GeltraxGT/auction-bandwidth](https://github.com/GeltraxGT/auction-bandwidth) |
| [mirror-state](mirror-state/) | Server mirrors client state so UI never waits: optimistic ops, reconciliation, conflict surfacing protocol. | [GeltraxGT/mirror-state](https://github.com/GeltraxGT/mirror-state) |
| | | **Crazy slate 3 (living systems)** |
| [rosetta-gateway](rosetta-gateway/) | Universal translator between protocols — canonical message model, adapters, lossy-translation accounting | [GeltraxGT/rosetta-gateway](https://github.com/GeltraxGT/rosetta-gateway) |
| [dreamcompiler](dreamcompiler/) | Code that rewrites itself: profile-guided specialisation with guards, deopt and rollback. Research example, not a production JIT. | [GeltraxGT/dreamcompiler](https://github.com/GeltraxGT/dreamcompiler) |
| [latency-weather](latency-weather/) | Internet weather forecast: model link latency as weather systems, forecast congestion, route by forecast. | [GeltraxGT/latency-weather](https://github.com/GeltraxGT/latency-weather) |
| [agent-parliament](agent-parliament/) | Agents legislate: propose, debate with evidence, vote, sunset bad laws — a governance protocol for shared systems | [GeltraxGT/agent-parliament](https://github.com/GeltraxGT/agent-parliament) |
| [codebase-ecosystem](codebase-ecosystem/) | Repos as organisms: modules compete/cooperate, dead code starves, useful code spreads. Ecosystem simulation with health metrics. | [GeltraxGT/codebase-ecosystem](https://github.com/GeltraxGT/codebase-ecosystem) |
| [self-healing-web](self-healing-web/) | Sites repair themselves: broken links/assets healed from mirrors/fossils/peers, patches with provenance, semantic damage refused. | [GeltraxGT/self-healing-web](https://github.com/GeltraxGT/self-healing-web) |
| [sleep-compute](sleep-compute/) | Idle devices compute overnight: migrating work units, checkpoints, redundancy verification, wake-up deadlines. | [GeltraxGT/sleep-compute](https://github.com/GeltraxGT/sleep-compute) |
| [memory-palace](memory-palace/) | Spatial memory protocol for agents: memories in rooms, retrieval by walking, forgetting by decay. Research toy with honest benchmark vs flat keyword store. | [GeltraxGT/memory-palace](https://github.com/GeltraxGT/memory-palace) |
| [bug-hunter-agents](bug-hunter-agents/) | Agents hunt bugs: boundary/mutation/stateful fuzzing hunters, minimised findings, novelty bounties. Seeded bugs, toy targets, honest benchmark. | [GeltraxGT/bug-hunter-agents](https://github.com/GeltraxGT/bug-hunter-agents) |
| [living-docs](living-docs/) | Documentation that tests itself: doc examples execute continuously, drift is detected, docs propose their own corrections with evidence. | [GeltraxGT/living-docs](https://github.com/GeltraxGT/living-docs) |
| | | **Crazy slate 4** |
| [fractal-api](fractal-api/) | Self-similar recursive APIs: every resource contains sub-APIs with the same shape. Zoom, depth budgets, fractal caching. Crazy slate 4 research example. | [GeltraxGT/fractal-api](https://github.com/GeltraxGT/fractal-api) |
| [gravity-wells](gravity-wells/) | Data gravity: compute autonomously migrates toward heavy datasets — wells form, migration cost vs locality decided by a physics model. | [GeltraxGT/gravity-wells](https://github.com/GeltraxGT/gravity-wells) |
| [mirror-world](mirror-world/) | Digital twin protocol: physical system mirrored in software, twin predicts, divergence alarms, what-if before touching real. Crazy slate 4. | [GeltraxGT/mirror-world](https://github.com/GeltraxGT/mirror-world) |
| [attention-protocol](attention-protocol/) | Bandwidth allocated by attention: focus earns priority, background yields, fairness floor, fraud detection. Research example. | [GeltraxGT/attention-protocol](https://github.com/GeltraxGT/attention-protocol) |
| [language-evolution](language-evolution/) | Agents evolve their own protocol language: invented codes, dialects, translation. Simulation, honest benchmark. | [GeltraxGT/language-evolution](https://github.com/GeltraxGT/language-evolution) |
| [diplomacy-protocol](diplomacy-protocol/) | Systems negotiate treaties: rate/trust agreements, violation proofs, sanctions, alliances, reputation. Simulation research example. | [GeltraxGT/diplomacy-protocol](https://github.com/GeltraxGT/diplomacy-protocol) |
| [timebank](timebank/) | Latency trading market: bank patience, spend on urgency, borrow against future patience. Crazy Concepts slate 4. | [GeltraxGT/timebank](https://github.com/GeltraxGT/timebank) |
| [seed-protocol](seed-protocol/) | Tiny seed grows whole app: procedural generation protocol — kilobyte seed + deterministic growth rules expand into a full site/app/data, mutations create variants. | [GeltraxGT/seed-protocol](https://github.com/GeltraxGT/seed-protocol) |
| [immune-protocol](immune-protocol/) | Network immune system: antibody detectors, memory cells, vaccination. Simulation. | [GeltraxGT/immune-protocol](https://github.com/GeltraxGT/immune-protocol) |
| [dream-consolidation](dream-consolidation/) | Systems that dream offline: replay, consolidate, prune, rehearse — wake smarter. Research example with honest benchmark. | [GeltraxGT/dream-consolidation](https://github.com/GeltraxGT/dream-consolidation) |
| | | **Crazy slate 5 (nature patterns)** |
| [resonance-protocol](resonance-protocol/) | Requests as waves: identical requests amplify into standing-wave caches, opposing requests cancel by destructive interference. Simulation + spec + honest benchmark. | [GeltraxGT/resonance-protocol](https://github.com/GeltraxGT/resonance-protocol) |
| [sandcastle-protocol](sandcastle-protocol/) | Services built to dissolve: tide erases everything, rebuild from recipe, carry out state that must survive. Simulation. | [GeltraxGT/sandcastle-protocol](https://github.com/GeltraxGT/sandcastle-protocol) |
| [origami-protocol](origami-protocol/) | Fold/unfold data: structures fold flat along crease patterns (schemas), unfold into shape on arrival. | [GeltraxGT/origami-protocol](https://github.com/GeltraxGT/origami-protocol) |
| [glacier-protocol](glacier-protocol/) | Slow data: deep storage that moves like a glacier — calving chunks, moraine metadata, retrieval by drilling cores. Simulation with honest cost model. | [GeltraxGT/glacier-protocol](https://github.com/GeltraxGT/glacier-protocol) |
| [fermentation-protocol](fermentation-protocol/) | Data improves with age: raw events ferment into refined knowledge via starter cultures; spoilage when neglected. Simulation with honest benchmarks. | [GeltraxGT/fermentation-protocol](https://github.com/GeltraxGT/fermentation-protocol) |
| [cartographer-protocol](cartographer-protocol/) | APIs map themselves: traffic draws the map, explorers probe unknown territory, staleness measured under churn | [GeltraxGT/cartographer-protocol](https://github.com/GeltraxGT/cartographer-protocol) |
| [pollinator-protocol](pollinator-protocol/) | Agents carry context between isolated services like pollen — cross-pollination, contamination and rejection policies, simulated honestly. | [GeltraxGT/pollinator-protocol](https://github.com/GeltraxGT/pollinator-protocol) |
| [mycelium-network](mycelium-network/) | Fungal routing: hyphae grow toward resources, thicken on success, prune when unused — vs Dijkstra under failures | [GeltraxGT/mycelium-network](https://github.com/GeltraxGT/mycelium-network) |
| [constellation-protocol](constellation-protocol/) | Naming by relative position: services located by landmark constellations, not addresses. Crazy slate 5 simulation. | [GeltraxGT/constellation-protocol](https://github.com/GeltraxGT/constellation-protocol) |
| [chorus-protocol](chorus-protocol/) | Consensus by synchronisation: firefly/Kuramoto phase coupling, quorum when phases lock, split-brain as two choruses. Simulation, honest benchmarks. | [GeltraxGT/chorus-protocol](https://github.com/GeltraxGT/chorus-protocol) |
| | | **Crazy slate 6 (craft and instruments)** |
| [canal-lock-protocol](canal-lock-protocol/) | Rate limiting as canal locks: chambers batch boats through level changes, bursts smoothed at latency cost. Crazy slate 6. | [GeltraxGT/canal-lock-protocol](https://github.com/GeltraxGT/canal-lock-protocol) |
| [compass-protocol](compass-protocol/) | Direction not destination: gradient-following routing toward improving signals, with declination and local-minima traps. Simulation. | [GeltraxGT/compass-protocol](https://github.com/GeltraxGT/compass-protocol) |
| [observatory-protocol](observatory-protocol/) | Scarce instrument scheduling: telescope time vs seeing, weather and target-of-opportunity interrupts (simulation) | [GeltraxGT/observatory-protocol](https://github.com/GeltraxGT/observatory-protocol) |
| [lighthouse-protocol](lighthouse-protocol/) | Beacons guide lost requests through fog: rotating keepers, beam sweeps, triangulation, false lights. Crazy slate 6. | [GeltraxGT/lighthouse-protocol](https://github.com/GeltraxGT/lighthouse-protocol) |
| [kintsugi-protocol](kintsugi-protocol/) | Visible mending of broken data: gold seams record provenance, repaired records carry scar history. Crazy slate 6. | [GeltraxGT/kintsugi-protocol](https://github.com/GeltraxGT/kintsugi-protocol) |
| [quipu-protocol](quipu-protocol/) | Knotted-cord records: data in knot type, position and colour, checksum knots and a summary cord | [GeltraxGT/quipu-protocol](https://github.com/GeltraxGT/quipu-protocol) |
| [sonar-protocol](sonar-protocol/) | Discovery by ping and echo: active sonar reveals topology but announces you; passive listening stays stealthy. Simulation + RFC-style spec. | [GeltraxGT/sonar-protocol](https://github.com/GeltraxGT/sonar-protocol) |
| [labyrinth-protocol](labyrinth-protocol/) | Maze routing with an Ariadne thread: breadcrumbs, backtracking, and a minotaur that moves the walls. | [GeltraxGT/labyrinth-protocol](https://github.com/GeltraxGT/labyrinth-protocol) |
| [elevator-protocol](elevator-protocol/) | Request batching as elevator scheduling: SCAN/LOOK sweeps, collective control, express zones, destination dispatch. | [GeltraxGT/elevator-protocol](https://github.com/GeltraxGT/elevator-protocol) |
| [railway-protocol](railway-protocol/) | Request scheduling as railway signalling: block sections, single-track stretches, timetables, expresses vs locals, deadlock prevention. Crazy slate 6. | [GeltraxGT/railway-protocol](https://github.com/GeltraxGT/railway-protocol) |
| | | **Crazy slate 7 (elements and workshops)** |
| [coral-protocol](coral-protocol/) | Reef accretion architecture: services grow layer by layer, symbionts help, bleaching sheds them under stress, storms break and regrow. Simulation with honest benchmarks. | [GeltraxGT/coral-protocol](https://github.com/GeltraxGT/coral-protocol) |
| [clockwork-protocol](clockwork-protocol/) | Deterministic tick scheduling as clockwork — escapement, gear ratios, mainspring energy budget, jewel bearings. Simulation with honest benchmarks. | [GeltraxGT/clockwork-protocol](https://github.com/GeltraxGT/clockwork-protocol) |
| [garden-protocol](garden-protocol/) | Companion planting for services: neighbours that help or harm, seasons, weeds, soil nutrients, crop rotation. | [GeltraxGT/garden-protocol](https://github.com/GeltraxGT/garden-protocol) |
| [kite-protocol](kite-protocol/) | Tethered edge compute: kites fly on demand wind, string tension is the budget, gusts crash them | [GeltraxGT/kite-protocol](https://github.com/GeltraxGT/kite-protocol) |
| [watershed-protocol](watershed-protocol/) | Data catchment: tributaries, dams, floodplains and confluence aggregation for event streams (simulation) | [GeltraxGT/watershed-protocol](https://github.com/GeltraxGT/watershed-protocol) |
| [kiln-protocol](kiln-protocol/) | Batch transformation by firing: temperature curves, cone equivalents, glaze maturation, thermal-shock cracking, kiln packing — simulation with honest benchmark vs continuous processing. | [GeltraxGT/kiln-protocol](https://github.com/GeltraxGT/kiln-protocol) |
| [loom-protocol](loom-protocol/) | Weaving execution threads: warp structure, weft requests, pattern drafts, broken threads. Concurrency as textile. | [GeltraxGT/loom-protocol](https://github.com/GeltraxGT/loom-protocol) |
| [hourglass-protocol](hourglass-protocol/) | Time budgets as sand: tasks are grains, the neck is concurrency, flipping resets the budget at a cost. Simulation with honest benchmark. | [GeltraxGT/hourglass-protocol](https://github.com/GeltraxGT/hourglass-protocol) |
| [bridge-protocol](bridge-protocol/) | Cross-service bridges: load limits, congestion tolls, inspection closures, drawbridge batching, resonance danger. Simulation. | [GeltraxGT/bridge-protocol](https://github.com/GeltraxGT/bridge-protocol) |
| [alchemy-protocol](alchemy-protocol/) | Transmutation pipelines: lead data refined through stages into gold, philosopher-stone catalyst cache, honest benchmark vs single-pass ETL | [GeltraxGT/alchemy-protocol](https://github.com/GeltraxGT/alchemy-protocol) |
| | | **Crazy slate 8 (signals and slow systems)** |
| [semaphore-protocol](semaphore-protocol/) | Flag signalling as an ultra-low-bandwidth protocol: two-arm symbols, relay towers, fog, repetition coding, priority flags. Honest benchmark vs radio/packet links. | [GeltraxGT/semaphore-protocol](https://github.com/GeltraxGT/semaphore-protocol) |
| [bonsai-protocol](bonsai-protocol/) | Pruning as architecture: services kept small by deliberate pruning, wiring, repotting and seasons — simulation with honest benchmark vs unpruned growth. | [GeltraxGT/bonsai-protocol](https://github.com/GeltraxGT/bonsai-protocol) |
| [phoenix-protocol](phoenix-protocol/) | Designed crash-and-rebirth: services burn on schedule, ash seed survives, rebirth clean — benchmarked against never-restart and rolling restart under accumulating rot. | [GeltraxGT/phoenix-protocol](https://github.com/GeltraxGT/phoenix-protocol) |
| [volcano-protocol](volcano-protocol/) | Pressure systems for accumulating work: magma chamber backlog, vents, eruption as catastrophic flush, lava writes, ash degradation vs steady backpressure. Simulation with honest benchmark. | [GeltraxGT/volcano-protocol](https://github.com/GeltraxGT/volcano-protocol) |
| [windmill-protocol](windmill-protocol/) | Energy-harvesting compute: sails catch variable power, millstones grind batch work, reefing in storms, idle in calm, flour storage. Simulation with honest benchmark vs grid. | [GeltraxGT/windmill-protocol](https://github.com/GeltraxGT/windmill-protocol) |
| [thermostat-protocol](thermostat-protocol/) | Control loops for autoscaling, borrowed from the thermostat: bang-bang vs hysteresis vs anticipator vs PID. Simulation, honest benchmark. | [GeltraxGT/thermostat-protocol](https://github.com/GeltraxGT/thermostat-protocol) |
| [tea-ceremony-protocol](tea-ceremony-protocol/) | Ritual handshake as anti-abuse friction — deliberate slow negotiation vs instant hello, simulated and benchmarked honestly. Crazy slate 8. | [GeltraxGT/tea-ceremony-protocol](https://github.com/GeltraxGT/tea-ceremony-protocol) |
| [pneumatic-protocol](pneumatic-protocol/) | Tube transport for messages: capsules, diverters, blockages, physical exclusivity vs packet switching. Simulation, honest benchmark. | [GeltraxGT/pneumatic-protocol](https://github.com/GeltraxGT/pneumatic-protocol) |
| [archive-protocol](archive-protocol/) | Reading-room storage: request slips, archivist retrieval, restoration queue, provenance chains, digitisation on demand — vs hot storage. Crazy Concepts slate 8. | [GeltraxGT/archive-protocol](https://github.com/GeltraxGT/archive-protocol) |
| [traffic-protocol](traffic-protocol/) | Signal timing for request flow — green waves, phase splits, pedestrian phases, gridlock, adaptive signals. Crazy slate 8: spec, simulation, honest benchmark. | [GeltraxGT/traffic-protocol](https://github.com/GeltraxGT/traffic-protocol) |
| | | **Crazy slate 9 (encryption and hidden communication)** |
| [rotor-protocol](rotor-protocol/) | Rotatory per-message key rotation — research toy simulation of ratcheting encryption, compromise windows and rekey recovery. NOT production cryptography. | [GeltraxGT/rotor-protocol](https://github.com/GeltraxGT/rotor-protocol) |
| [veil-protocol](veil-protocol/) | Metadata-resistant messaging simulation: cover traffic, constant-rate sending, padding, mix delays, sealed sender. Research toy. | [GeltraxGT/veil-protocol](https://github.com/GeltraxGT/veil-protocol) |
| [synapse-protocol](synapse-protocol/) | Better-than-MCP agent/tool communication: binary framing, capability tokens, streaming partial results (research toy, modelled baseline) | [GeltraxGT/synapse-protocol](https://github.com/GeltraxGT/synapse-protocol) |
| [prism-protocol](prism-protocol/) | Split-spectrum communication: secret-share a message across N channels, any k reconstruct. Research toy. | [GeltraxGT/prism-protocol](https://github.com/GeltraxGT/prism-protocol) |
| [honeycomb-protocol](honeycomb-protocol/) | Group E2E encryption at scale — tree keys, honeycomb cells, join/leave secrecy (research toy, MLS-inspired) | [GeltraxGT/honeycomb-protocol](https://github.com/GeltraxGT/honeycomb-protocol) |
| [chronokey-protocol](chronokey-protocol/) | Time-window keys: expiry and delayed decryption by mathematics, not server trust (research toy simulation) | [GeltraxGT/chronokey-protocol](https://github.com/GeltraxGT/chronokey-protocol) |
| [mirage-protocol](mirage-protocol/) | Decoy / plausible-deniability communication — research-toy simulation of deniable encryption, decoy volumes and traffic mirages, and why deniability largely fails in practice | [GeltraxGT/mirage-protocol](https://github.com/GeltraxGT/mirage-protocol) |
| [quorum-protocol](quorum-protocol/) | Threshold communication: k-of-n approvals, no single device can act alone — research toy simulation | [GeltraxGT/quorum-protocol](https://github.com/GeltraxGT/quorum-protocol) |
| [darkroom-protocol](darkroom-protocol/) | Rendezvous without a directory: rotating dead-drops from a shared secret (research toy simulation) | [GeltraxGT/darkroom-protocol](https://github.com/GeltraxGT/darkroom-protocol) |
| [aegis-protocol](aegis-protocol/) | Modular next-gen handshake suite: hybrid classical+post-quantum negotiation, downgrade protection, rotating suites — research toy simulation | [GeltraxGT/aegis-protocol](https://github.com/GeltraxGT/aegis-protocol) |
| | | **Crazy slate 10 (old instruments)** |
| [sextant-protocol](sextant-protocol/) | Position fixing from angles to landmarks — dead reckoning between fixes, error ellipses, localisation without GPS. Simulation. | [GeltraxGT/sextant-protocol](https://github.com/GeltraxGT/sextant-protocol) |
| [astrolabe-protocol](astrolabe-protocol/) | Analog computation plates: rotating rete, stereographic projection, precomputed latitude plates vs live digital computation. Research toy. | [GeltraxGT/astrolabe-protocol](https://github.com/GeltraxGT/astrolabe-protocol) |
| [sundial-protocol](sundial-protocol/) | Time from shadows: scheduling by environment, not clocks — a crazy-concepts research toy | [GeltraxGT/sundial-protocol](https://github.com/GeltraxGT/sundial-protocol) |
| [abacus-protocol](abacus-protocol/) | Bead arithmetic as visible state: soroban registers, carry propagation, error detection by bead position. Research toy. | [GeltraxGT/abacus-protocol](https://github.com/GeltraxGT/abacus-protocol) |
| [telegraph-protocol](telegraph-protocol/) | Morse-era messaging as a protocol: variable-length codes, operator skill, line noise, relay repeaters, priority telegrams. Simulation with honest benchmark vs fixed-length codes. | [GeltraxGT/telegraph-protocol](https://github.com/GeltraxGT/telegraph-protocol) |
| [typewriter-protocol](typewriter-protocol/) | Mechanical text entry simulated: typebar jams, ribbon ink, carriage returns, layouts under speed | [GeltraxGT/typewriter-protocol](https://github.com/GeltraxGT/typewriter-protocol) |
| [phonograph-protocol](phonograph-protocol/) | Groove storage as a protocol shape: wear per play, needle skipping, cylinder vs disc, degradation copies vs digital. Crazy slate 10 research toy. | [GeltraxGT/phonograph-protocol](https://github.com/GeltraxGT/phonograph-protocol) |
| [kaleidoscope-protocol](kaleidoscope-protocol/) | Symmetry generation: mirrors multiply a small wedge into patterns — symmetry as compression and error detection (research toy) | [GeltraxGT/kaleidoscope-protocol](https://github.com/GeltraxGT/kaleidoscope-protocol) |
| [periscope-protocol](periscope-protocol/) | Indirect observation protocol: mirrors relay a narrow view around obstacles, exposure risk when raised, sweeping scans. Research toy simulation. | [GeltraxGT/periscope-protocol](https://github.com/GeltraxGT/periscope-protocol) |
| [barometer-protocol](barometer-protocol/) | Pressure forecasting: falling glass, tendency vs absolute, aneroid lag, false alarms. Research toy simulation. | [GeltraxGT/barometer-protocol](https://github.com/GeltraxGT/barometer-protocol) |
| | | **Slate 11 (sky and sea)** |
| [current-protocol](current-protocol/) | Ocean current routing: gyres, boundary currents, drift bottles, conveyor. Free transport if you wait. Research toy simulation. | [GeltraxGT/current-protocol](https://github.com/GeltraxGT/current-protocol) |
| [orbit-protocol](orbit-protocol/) | Satellite handover protocol simulation: LEO passes, Doppler, ground-station scheduling, store-carry between passes. Crazy slate 11 research toy. | [GeltraxGT/orbit-protocol](https://github.com/GeltraxGT/orbit-protocol) |
| [comet-protocol](comet-protocol/) | Periodic visitors: eccentric-orbit cache, prediction windows, tail shedding — honest benchmark vs always-on | [GeltraxGT/comet-protocol](https://github.com/GeltraxGT/comet-protocol) |
| [eclipse-protocol](eclipse-protocol/) | Predictable shadow outages: totality windows, corona partial service, preparation before darkness — research toy simulation | [GeltraxGT/eclipse-protocol](https://github.com/GeltraxGT/eclipse-protocol) |
| [aurora-protocol](aurora-protocol/) | Aurora Protocol — solar-storm interference, degraded modes, honest benchmark (research toy simulation) | [GeltraxGT/aurora-protocol](https://github.com/GeltraxGT/aurora-protocol) |
| [abyss-protocol](abyss-protocol/) | Deep-ocean storage as a protocol shape: pressure, darkness, slow retrieval, marine snow — honest simulation benchmark vs surface archive | [GeltraxGT/abyss-protocol](https://github.com/GeltraxGT/abyss-protocol) |
| [anchor-protocol](anchor-protocol/) | Stability anchoring as a protocol: scope, dragging detection, swinging circle vs dynamic positioning — honest benchmark | [GeltraxGT/anchor-protocol](https://github.com/GeltraxGT/anchor-protocol) |
| [sail-protocol](sail-protocol/) | Wind routing: tacking, points of sail, apparent wind, weather routing vs motoring — honest simulation | [GeltraxGT/sail-protocol](https://github.com/GeltraxGT/sail-protocol) |
| [pearl-protocol](pearl-protocol/) | Slow accretion value: nacre layers, years to form, harvest destroys the oyster. Research-toy simulation, honest benchmark. | [GeltraxGT/pearl-protocol](https://github.com/GeltraxGT/pearl-protocol) |
| [maelstrom-protocol](maelstrom-protocol/) | Vortex load: hot partitions attract load, debris accumulates, escape takes velocity. Research toy simulation with honest benchmark. | [GeltraxGT/maelstrom-protocol](https://github.com/GeltraxGT/maelstrom-protocol) |
| | | **Restless** |
| [restless](restless/) | Restless — no REST, no cache, no polling. Live state protocol: subscribe to state, server pushes diffs. Core + Edge + Blob + Bridge. | [GeltraxGT/restless](https://github.com/GeltraxGT/restless) |

## About the projects

Most of these are small, honest protocol experiments: a specification (`SPEC.md`),
a Python reference implementation or simulation, tests, and a benchmark against an
incumbent or baseline — including the losses. A few are real systems: **Restless**
is a working protocol (JSON over WebSocket, replacing REST + cache + polling) with
193 tests and a conformance suite; the rest are research toys and demos, and their
READMEs say so.

## Layout

```
Protocols/
├── README.md          # this index
├── INVENTORY.md       # every folder, its source repo and source commit
├── pulse-protocol/    # one folder per protocol
├── teleport-rpc/
├── restless/
└── ...                # 121 folders in total
```

## Licence

Each folder keeps its own `LICENSE` file (MIT unless that folder says otherwise).
