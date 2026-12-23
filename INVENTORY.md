# Protocols consolidation — inventory

Source of truth: remote main-branch trees on GitHub (GeltraxGT), verified via API.

Included: 121 repos. Missing/failed: 0.

| repo | slate | folder | remote main SHA | description |
|---|---|---|---|---|
| pulse-protocol | Future Stack | pulse-protocol/ | db0c7ed | Pulse Protocol — what if HTTP were designed today for APIs? Binary framed multiplexed wire protocol, RFC-style spec, conformance tests, honest benchmarks vs HTTP/1.1. Research toy. |
| whisper-encryption | Future Stack | whisper-encryption/ | a3de4a2 | Whisper Encryption — a research-toy AEAD construction: SIV-style nonce-misuse-resistant ChaCha20-Poly1305 with echo-masked tag. Do not use in production. |
| getter-gateway | Future Stack | getter-gateway/ | 828367a | Smart API gateway that makes fetching fast: request coalescing, stale-while-revalidate cache, predictive prefetch, adaptive TTL, circuit breaker. |
| meshname | Future Stack | meshname/ | d90f773 | MeshName: self-certifying names, signed records, gossip propagation. A naming protocol with no central registry. Crazy Concepts Future Stack. |
| fluxdb | Future Stack | fluxdb/ | 627a188 | Log-structured storage engine with time-decayed flux compaction and a learned index per segment. Crazy Concepts Future Stack. |
| echosync | Future Stack | echosync/ | e979373 | EchoSync: offline-first CRDT sync protocol — delta encoding, causal history compression, proven convergence |
| lattice-handshake | Future Stack | lattice-handshake/ | 1db8bc1 | Educational toy: lattice (Module-LWE) KEM + hybrid X25519 post-quantum handshake, TLS-like, pure Python. Insecure parameters — learn, do not deploy. |
| bolt-format | Future Stack | bolt-format/ | 2a76133 | Bolt Format — zero-copy binary serialisation: schema-less tags, string interning, random access without full parse. Crazy Concepts Future Stack. |
| smartroute | Future Stack | smartroute/ | eae1a39 | Latency-aware routing protocol simulation: probe, gossip, route around congestion and failures vs static shortest-path baseline |
| capability-id | Future Stack | capability-id/ | d8519dc | CapabilityID — passwordless identity: keypair identity, signed-challenge login, attenuable capability tokens. No passwords, no central IdP. Research toy. |
| teleport-rpc | Connections | teleport-rpc/ | b5119c4 | Code moves to the data: ship a sandboxed function to the dataset, only the result returns. |
| gravity-api | Connections | gravity-api/ | ab2126f | Anti-REST intent protocol: declare freshness budgets, server gravity-pulls updates only when worth it |
| dreamcache | Connections | dreamcache/ | f897e0b | Speculative backend: the server dreams your next requests and precomputes them during idle time. |
| hive-mesh | Connections | hive-mesh/ | 8a993b3 | Visitors relay for each other — browser-to-browser mesh protocol simulation; peers cache and serve site assets, site survives origin death |
| capsule-web | Connections | capsule-web/ | 3280920 | Websites as signed capsules: one file, offline-first, delta sync on reconnect. |
| agent-market | Connections | agent-market/ | 00d36f2 | Agents discover and hire each other: capability ads, bidding, escrow, verification, reputation. Simulated credits, RFC-style spec. |
| river-streams | Connections | river-streams/ | c961092 | Backpressure-native streaming protocol: credits, quality degradation, tributary merging, adaptive chunking |
| barter-protocol | Connections | barter-protocol/ | 5b57b76 | Every request negotiates: budget offers, representation counter-offers, adaptive degradation instead of errors. |
| ghost-messages | Connections | ghost-messages/ | 9b04991 | Messages that require sequential work to open, bind to one-time keys, and expire — research toy protocol. |
| replay-protocol | Connections | replay-protocol/ | cb15379 | Deterministic backend: every request a replayable capsule — time-travel debugging as a protocol |
| chameleon-protocol | Connections 2 | chameleon-protocol/ | db5cad2 | A protocol that morphs: starts as HTTP-like text, negotiates itself into binary/compressed/batched forms mid-connection, morphs back when idle. Spec + implementation + honest benchmark. |
| scent-routing | Connections 2 | scent-routing/ | 20ca852 | Ant-colony backend routing: pheromone trails, evaporation, emergent load balancing without a controller |
| fossil-web | Connections 2 | fossil-web/ | 7e43f55 | Append-only web: every version fossilised, time-addressable URLs, diffs between fossils |
| hologram-protocol | Connections 2 | hologram-protocol/ | 21eaa2a | Erasure-coded web: any k of n coded shards reconstruct the whole (Reed-Solomon over GF(256), stdlib only) |
| superposition-requests | Connections 2 | superposition-requests/ | b202564 | Quantum-inspired API: one request, many intents in superposition, server collapses to the best satisfiable branch and explains why. |
| sleepy-servers | Connections 2 | sleepy-servers/ | 3d8c4ca | Energy-aware backend protocol: servers sleep, wake on demand, requests carry wake budgets. Simulation + RFC-style spec. |
| thought-protocol | Connections 2 | thought-protocol/ | d03cace | Agents share reasoning, not just results: thought traces as protocol messages — hypotheses, evidence, confidence, challenges, retractions. |
| tide-sync | Connections 2 | tide-sync/ | c095675 | Delay-tolerant sync for intermittent links: store-carry-forward bundles, predicted tide windows, priority by expiry, custody transfer. Simulation + reference implementation, synthetic contact patterns. |
| auction-bandwidth | Connections 2 | auction-bandwidth/ | 30008a4 | Bandwidth auctioned per request: bid latency credits, fairness floor, credits earned by patience. |
| mirror-state | Connections 2 | mirror-state/ | d31d851 | Server mirrors client state so UI never waits: optimistic ops, reconciliation, conflict surfacing protocol. |
| rosetta-gateway | Crazy slate 3 (living systems) | rosetta-gateway/ | 2c8c74a | Universal translator between protocols — canonical message model, adapters, lossy-translation accounting |
| dreamcompiler | Crazy slate 3 (living systems) | dreamcompiler/ | 8974142 | Code that rewrites itself: profile-guided specialisation with guards, deopt and rollback. Research example, not a production JIT. |
| latency-weather | Crazy slate 3 (living systems) | latency-weather/ | c6a2f07 | Internet weather forecast: model link latency as weather systems, forecast congestion, route by forecast. |
| agent-parliament | Crazy slate 3 (living systems) | agent-parliament/ | f2f92ed | Agents legislate: propose, debate with evidence, vote, sunset bad laws — a governance protocol for shared systems |
| codebase-ecosystem | Crazy slate 3 (living systems) | codebase-ecosystem/ | 881c139 | Repos as organisms: modules compete/cooperate, dead code starves, useful code spreads. Ecosystem simulation with health metrics. |
| self-healing-web | Crazy slate 3 (living systems) | self-healing-web/ | 3a625bd | Sites repair themselves: broken links/assets healed from mirrors/fossils/peers, patches with provenance, semantic damage refused. |
| sleep-compute | Crazy slate 3 (living systems) | sleep-compute/ | 313a010 | Idle devices compute overnight: migrating work units, checkpoints, redundancy verification, wake-up deadlines. |
| memory-palace | Crazy slate 3 (living systems) | memory-palace/ | 25af129 | Spatial memory protocol for agents: memories in rooms, retrieval by walking, forgetting by decay. Research toy with honest benchmark vs flat keyword store. |
| bug-hunter-agents | Crazy slate 3 (living systems) | bug-hunter-agents/ | fadffdf | Agents hunt bugs: boundary/mutation/stateful fuzzing hunters, minimised findings, novelty bounties. Seeded bugs, toy targets, honest benchmark. |
| living-docs | Crazy slate 3 (living systems) | living-docs/ | 99eaf00 | Documentation that tests itself: doc examples execute continuously, drift is detected, docs propose their own corrections with evidence. |
| fractal-api | Crazy slate 4 | fractal-api/ | ced5dc9 | Self-similar recursive APIs: every resource contains sub-APIs with the same shape. Zoom, depth budgets, fractal caching. Crazy slate 4 research example. |
| gravity-wells | Crazy slate 4 | gravity-wells/ | 2a2339d | Data gravity: compute autonomously migrates toward heavy datasets — wells form, migration cost vs locality decided by a physics model. |
| mirror-world | Crazy slate 4 | mirror-world/ | 3189a5c | Digital twin protocol: physical system mirrored in software, twin predicts, divergence alarms, what-if before touching real. Crazy slate 4. |
| attention-protocol | Crazy slate 4 | attention-protocol/ | 621b5b5 | Bandwidth allocated by attention: focus earns priority, background yields, fairness floor, fraud detection. Research example. |
| language-evolution | Crazy slate 4 | language-evolution/ | f146d78 | Agents evolve their own protocol language: invented codes, dialects, translation. Simulation, honest benchmark. |
| diplomacy-protocol | Crazy slate 4 | diplomacy-protocol/ | 9c9b678 | Systems negotiate treaties: rate/trust agreements, violation proofs, sanctions, alliances, reputation. Simulation research example. |
| timebank | Crazy slate 4 | timebank/ | db0830f | Latency trading market: bank patience, spend on urgency, borrow against future patience. Crazy Concepts slate 4. |
| seed-protocol | Crazy slate 4 | seed-protocol/ | 14b034e | Tiny seed grows whole app: procedural generation protocol — kilobyte seed + deterministic growth rules expand into a full site/app/data, mutations create variants. |
| immune-protocol | Crazy slate 4 | immune-protocol/ | 656db3c | Network immune system: antibody detectors, memory cells, vaccination. Simulation. |
| dream-consolidation | Crazy slate 4 | dream-consolidation/ | 8d0e9c3 | Systems that dream offline: replay, consolidate, prune, rehearse — wake smarter. Research example with honest benchmark. |
| resonance-protocol | Crazy slate 5 (nature patterns) | resonance-protocol/ | c10b1a6 | Requests as waves: identical requests amplify into standing-wave caches, opposing requests cancel by destructive interference. Simulation + spec + honest benchmark. |
| sandcastle-protocol | Crazy slate 5 (nature patterns) | sandcastle-protocol/ | 7867c8c | Services built to dissolve: tide erases everything, rebuild from recipe, carry out state that must survive. Simulation. |
| origami-protocol | Crazy slate 5 (nature patterns) | origami-protocol/ | 853a29e | Fold/unfold data: structures fold flat along crease patterns (schemas), unfold into shape on arrival. |
| glacier-protocol | Crazy slate 5 (nature patterns) | glacier-protocol/ | 1a8a0d8 | Slow data: deep storage that moves like a glacier — calving chunks, moraine metadata, retrieval by drilling cores. Simulation with honest cost model. |
| fermentation-protocol | Crazy slate 5 (nature patterns) | fermentation-protocol/ | 4a58d41 | Data improves with age: raw events ferment into refined knowledge via starter cultures; spoilage when neglected. Simulation with honest benchmarks. |
| cartographer-protocol | Crazy slate 5 (nature patterns) | cartographer-protocol/ | 89f2769 | APIs map themselves: traffic draws the map, explorers probe unknown territory, staleness measured under churn |
| pollinator-protocol | Crazy slate 5 (nature patterns) | pollinator-protocol/ | ae03adf | Agents carry context between isolated services like pollen — cross-pollination, contamination and rejection policies, simulated honestly. |
| mycelium-network | Crazy slate 5 (nature patterns) | mycelium-network/ | 432ca83 | Fungal routing: hyphae grow toward resources, thicken on success, prune when unused — vs Dijkstra under failures |
| constellation-protocol | Crazy slate 5 (nature patterns) | constellation-protocol/ | 22cd183 | Naming by relative position: services located by landmark constellations, not addresses. Crazy slate 5 simulation. |
| chorus-protocol | Crazy slate 5 (nature patterns) | chorus-protocol/ | c5cd2a8 | Consensus by synchronisation: firefly/Kuramoto phase coupling, quorum when phases lock, split-brain as two choruses. Simulation, honest benchmarks. |
| canal-lock-protocol | Crazy slate 6 (craft and instruments) | canal-lock-protocol/ | f25c81a | Rate limiting as canal locks: chambers batch boats through level changes, bursts smoothed at latency cost. Crazy slate 6. |
| compass-protocol | Crazy slate 6 (craft and instruments) | compass-protocol/ | 0c7b515 | Direction not destination: gradient-following routing toward improving signals, with declination and local-minima traps. Simulation. |
| observatory-protocol | Crazy slate 6 (craft and instruments) | observatory-protocol/ | 86308cb | Scarce instrument scheduling: telescope time vs seeing, weather and target-of-opportunity interrupts (simulation) |
| lighthouse-protocol | Crazy slate 6 (craft and instruments) | lighthouse-protocol/ | 930db49 | Beacons guide lost requests through fog: rotating keepers, beam sweeps, triangulation, false lights. Crazy slate 6. |
| kintsugi-protocol | Crazy slate 6 (craft and instruments) | kintsugi-protocol/ | dcd15db | Visible mending of broken data: gold seams record provenance, repaired records carry scar history. Crazy slate 6. |
| quipu-protocol | Crazy slate 6 (craft and instruments) | quipu-protocol/ | f09c646 | Knotted-cord records: data in knot type, position and colour, checksum knots and a summary cord |
| sonar-protocol | Crazy slate 6 (craft and instruments) | sonar-protocol/ | 2a3c638 | Discovery by ping and echo: active sonar reveals topology but announces you; passive listening stays stealthy. Simulation + RFC-style spec. |
| labyrinth-protocol | Crazy slate 6 (craft and instruments) | labyrinth-protocol/ | f0935d1 | Maze routing with an Ariadne thread: breadcrumbs, backtracking, and a minotaur that moves the walls. |
| elevator-protocol | Crazy slate 6 (craft and instruments) | elevator-protocol/ | 773890d | Request batching as elevator scheduling: SCAN/LOOK sweeps, collective control, express zones, destination dispatch. |
| railway-protocol | Crazy slate 6 (craft and instruments) | railway-protocol/ | 2dfbeeb | Request scheduling as railway signalling: block sections, single-track stretches, timetables, expresses vs locals, deadlock prevention. Crazy slate 6. |
| coral-protocol | Crazy slate 7 (elements and workshops) | coral-protocol/ | d09b7f7 | Reef accretion architecture: services grow layer by layer, symbionts help, bleaching sheds them under stress, storms break and regrow. Simulation with honest benchmarks. |
| clockwork-protocol | Crazy slate 7 (elements and workshops) | clockwork-protocol/ | e7c35d4 | Deterministic tick scheduling as clockwork — escapement, gear ratios, mainspring energy budget, jewel bearings. Simulation with honest benchmarks. |
| garden-protocol | Crazy slate 7 (elements and workshops) | garden-protocol/ | dc4fd9d | Companion planting for services: neighbours that help or harm, seasons, weeds, soil nutrients, crop rotation. |
| kite-protocol | Crazy slate 7 (elements and workshops) | kite-protocol/ | bf7cc0b | Tethered edge compute: kites fly on demand wind, string tension is the budget, gusts crash them |
| watershed-protocol | Crazy slate 7 (elements and workshops) | watershed-protocol/ | a8ed2c3 | Data catchment: tributaries, dams, floodplains and confluence aggregation for event streams (simulation) |
| kiln-protocol | Crazy slate 7 (elements and workshops) | kiln-protocol/ | 6ab1ccd | Batch transformation by firing: temperature curves, cone equivalents, glaze maturation, thermal-shock cracking, kiln packing — simulation with honest benchmark vs continuous processing. |
| loom-protocol | Crazy slate 7 (elements and workshops) | loom-protocol/ | 80183ea | Weaving execution threads: warp structure, weft requests, pattern drafts, broken threads. Concurrency as textile. |
| hourglass-protocol | Crazy slate 7 (elements and workshops) | hourglass-protocol/ | e676121 | Time budgets as sand: tasks are grains, the neck is concurrency, flipping resets the budget at a cost. Simulation with honest benchmark. |
| bridge-protocol | Crazy slate 7 (elements and workshops) | bridge-protocol/ | c5d06d4 | Cross-service bridges: load limits, congestion tolls, inspection closures, drawbridge batching, resonance danger. Simulation. |
| alchemy-protocol | Crazy slate 7 (elements and workshops) | alchemy-protocol/ | 3334ee7 | Transmutation pipelines: lead data refined through stages into gold, philosopher-stone catalyst cache, honest benchmark vs single-pass ETL |
| semaphore-protocol | Crazy slate 8 (signals and slow systems) | semaphore-protocol/ | 515a67d | Flag signalling as an ultra-low-bandwidth protocol: two-arm symbols, relay towers, fog, repetition coding, priority flags. Honest benchmark vs radio/packet links. |
| bonsai-protocol | Crazy slate 8 (signals and slow systems) | bonsai-protocol/ | 1af1141 | Pruning as architecture: services kept small by deliberate pruning, wiring, repotting and seasons — simulation with honest benchmark vs unpruned growth. |
| phoenix-protocol | Crazy slate 8 (signals and slow systems) | phoenix-protocol/ | 5bcb76e | Designed crash-and-rebirth: services burn on schedule, ash seed survives, rebirth clean — benchmarked against never-restart and rolling restart under accumulating rot. |
| volcano-protocol | Crazy slate 8 (signals and slow systems) | volcano-protocol/ | 7a92c65 | Pressure systems for accumulating work: magma chamber backlog, vents, eruption as catastrophic flush, lava writes, ash degradation vs steady backpressure. Simulation with honest benchmark. |
| windmill-protocol | Crazy slate 8 (signals and slow systems) | windmill-protocol/ | f9c237f | Energy-harvesting compute: sails catch variable power, millstones grind batch work, reefing in storms, idle in calm, flour storage. Simulation with honest benchmark vs grid. |
| thermostat-protocol | Crazy slate 8 (signals and slow systems) | thermostat-protocol/ | 371ef60 | Control loops for autoscaling, borrowed from the thermostat: bang-bang vs hysteresis vs anticipator vs PID. Simulation, honest benchmark. |
| tea-ceremony-protocol | Crazy slate 8 (signals and slow systems) | tea-ceremony-protocol/ | 66dd3d6 | Ritual handshake as anti-abuse friction — deliberate slow negotiation vs instant hello, simulated and benchmarked honestly. Crazy slate 8. |
| pneumatic-protocol | Crazy slate 8 (signals and slow systems) | pneumatic-protocol/ | bf0a364 | Tube transport for messages: capsules, diverters, blockages, physical exclusivity vs packet switching. Simulation, honest benchmark. |
| archive-protocol | Crazy slate 8 (signals and slow systems) | archive-protocol/ | 2fded9d | Reading-room storage: request slips, archivist retrieval, restoration queue, provenance chains, digitisation on demand — vs hot storage. Crazy Concepts slate 8. |
| traffic-protocol | Crazy slate 8 (signals and slow systems) | traffic-protocol/ | 945658f | Signal timing for request flow — green waves, phase splits, pedestrian phases, gridlock, adaptive signals. Crazy slate 8: spec, simulation, honest benchmark. |
| rotor-protocol | Crazy slate 9 (encryption and hidden communication) | rotor-protocol/ | 8ac0741 | Rotatory per-message key rotation — research toy simulation of ratcheting encryption, compromise windows and rekey recovery. NOT production cryptography. |
| veil-protocol | Crazy slate 9 (encryption and hidden communication) | veil-protocol/ | 0bbf927 | Metadata-resistant messaging simulation: cover traffic, constant-rate sending, padding, mix delays, sealed sender. Research toy. |
| synapse-protocol | Crazy slate 9 (encryption and hidden communication) | synapse-protocol/ | da980d8 | Better-than-MCP agent/tool communication: binary framing, capability tokens, streaming partial results (research toy, modelled baseline) |
| prism-protocol | Crazy slate 9 (encryption and hidden communication) | prism-protocol/ | 88d014c | Split-spectrum communication: secret-share a message across N channels, any k reconstruct. Research toy. |
| honeycomb-protocol | Crazy slate 9 (encryption and hidden communication) | honeycomb-protocol/ | 9ed82d3 | Group E2E encryption at scale — tree keys, honeycomb cells, join/leave secrecy (research toy, MLS-inspired) |
| chronokey-protocol | Crazy slate 9 (encryption and hidden communication) | chronokey-protocol/ | 5e7aee8 | Time-window keys: expiry and delayed decryption by mathematics, not server trust (research toy simulation) |
| mirage-protocol | Crazy slate 9 (encryption and hidden communication) | mirage-protocol/ | f2c42fd | Decoy / plausible-deniability communication — research-toy simulation of deniable encryption, decoy volumes and traffic mirages, and why deniability largely fails in practice |
| quorum-protocol | Crazy slate 9 (encryption and hidden communication) | quorum-protocol/ | a0b12ba | Threshold communication: k-of-n approvals, no single device can act alone — research toy simulation |
| darkroom-protocol | Crazy slate 9 (encryption and hidden communication) | darkroom-protocol/ | b444241 | Rendezvous without a directory: rotating dead-drops from a shared secret (research toy simulation) |
| aegis-protocol | Crazy slate 9 (encryption and hidden communication) | aegis-protocol/ | 4a46ace | Modular next-gen handshake suite: hybrid classical+post-quantum negotiation, downgrade protection, rotating suites — research toy simulation |
| sextant-protocol | Crazy slate 10 (old instruments) | sextant-protocol/ | 8624d5b | Position fixing from angles to landmarks — dead reckoning between fixes, error ellipses, localisation without GPS. Simulation. |
| astrolabe-protocol | Crazy slate 10 (old instruments) | astrolabe-protocol/ | db81a63 | Analog computation plates: rotating rete, stereographic projection, precomputed latitude plates vs live digital computation. Research toy. |
| sundial-protocol | Crazy slate 10 (old instruments) | sundial-protocol/ | 5a5aa81 | Time from shadows: scheduling by environment, not clocks — a crazy-concepts research toy |
| abacus-protocol | Crazy slate 10 (old instruments) | abacus-protocol/ | 831b77b | Bead arithmetic as visible state: soroban registers, carry propagation, error detection by bead position. Research toy. |
| telegraph-protocol | Crazy slate 10 (old instruments) | telegraph-protocol/ | 660d8f3 | Morse-era messaging as a protocol: variable-length codes, operator skill, line noise, relay repeaters, priority telegrams. Simulation with honest benchmark vs fixed-length codes. |
| typewriter-protocol | Crazy slate 10 (old instruments) | typewriter-protocol/ | 333c3ac | Mechanical text entry simulated: typebar jams, ribbon ink, carriage returns, layouts under speed |
| phonograph-protocol | Crazy slate 10 (old instruments) | phonograph-protocol/ | a61a643 | Groove storage as a protocol shape: wear per play, needle skipping, cylinder vs disc, degradation copies vs digital. Crazy slate 10 research toy. |
| kaleidoscope-protocol | Crazy slate 10 (old instruments) | kaleidoscope-protocol/ | cdadcb2 | Symmetry generation: mirrors multiply a small wedge into patterns — symmetry as compression and error detection (research toy) |
| periscope-protocol | Crazy slate 10 (old instruments) | periscope-protocol/ | 245f92f | Indirect observation protocol: mirrors relay a narrow view around obstacles, exposure risk when raised, sweeping scans. Research toy simulation. |
| barometer-protocol | Crazy slate 10 (old instruments) | barometer-protocol/ | b156ff5 | Pressure forecasting: falling glass, tendency vs absolute, aneroid lag, false alarms. Research toy simulation. |
| current-protocol | Slate 11 (sky and sea) | current-protocol/ | 0783a42 | Ocean current routing: gyres, boundary currents, drift bottles, conveyor. Free transport if you wait. Research toy simulation. |
| orbit-protocol | Slate 11 (sky and sea) | orbit-protocol/ | 4a397ad | Satellite handover protocol simulation: LEO passes, Doppler, ground-station scheduling, store-carry between passes. Crazy slate 11 research toy. |
| comet-protocol | Slate 11 (sky and sea) | comet-protocol/ | 8e89d0b | Periodic visitors: eccentric-orbit cache, prediction windows, tail shedding — honest benchmark vs always-on |
| eclipse-protocol | Slate 11 (sky and sea) | eclipse-protocol/ | 5cd7f31 | Predictable shadow outages: totality windows, corona partial service, preparation before darkness — research toy simulation |
| aurora-protocol | Slate 11 (sky and sea) | aurora-protocol/ | 4a44b67 | Aurora Protocol — solar-storm interference, degraded modes, honest benchmark (research toy simulation) |
| abyss-protocol | Slate 11 (sky and sea) | abyss-protocol/ | 69c6a43 | Deep-ocean storage as a protocol shape: pressure, darkness, slow retrieval, marine snow — honest simulation benchmark vs surface archive |
| anchor-protocol | Slate 11 (sky and sea) | anchor-protocol/ | 466cb13 | Stability anchoring as a protocol: scope, dragging detection, swinging circle vs dynamic positioning — honest benchmark |
| sail-protocol | Slate 11 (sky and sea) | sail-protocol/ | 6ffed63 | Wind routing: tacking, points of sail, apparent wind, weather routing vs motoring — honest simulation |
| pearl-protocol | Slate 11 (sky and sea) | pearl-protocol/ | 133e5cf | Slow accretion value: nacre layers, years to form, harvest destroys the oyster. Research-toy simulation, honest benchmark. |
| maelstrom-protocol | Slate 11 (sky and sea) | maelstrom-protocol/ | 491326c | Vortex load: hot partitions attract load, debris accumulates, escape takes velocity. Research toy simulation with honest benchmark. |
| restless | Restless | restless/ | 6ae7e7a | Restless — no REST, no cache, no polling. Live state protocol: subscribe to state, server pushes diffs. Core + Edge + Blob + Bridge. |

## Missing / failed


## Excluded (not in scope)

- restless-go, restless-python — separate repos, pending the user's word.
- All non-protocol repos (Ask My Repos, CI Healer, Agent Swarm Theatre, Living Talk, PulseBoard, etc.).
- All Geltrax69 repos.
- Local -a/-b/-c/-int/scaffold work copies under ~/workspace/ (not published repos).
