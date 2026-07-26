let selected = "N11";
let pathDisplayMode = "selected";
const NS = "http://www.w3.org/2000/svg";
const GX = 130, GY = 110, OX = 65, OY = 65;
let lastState = null;
let lastNodesById = {};
let prevNextHop = {};

function svgPos(x, y) { return [OX + x * GX, OY + y * GY]; }
function tupleKey(a, b) { return [a, b].sort().join("-"); }

function showFeedback(msg, type = "info") {
  const bar = document.getElementById("feedback-banner");
  const text = document.getElementById("feedback-text");
  text.textContent = msg;
  if (type === "danger") {
    bar.style.background = "rgba(239, 68, 68, 0.15)";
    bar.style.borderColor = "rgba(239, 68, 68, 0.4)";
    bar.style.color = "#fca5a5";
  } else if (type === "warn") {
    bar.style.background = "rgba(245, 158, 11, 0.15)";
    bar.style.borderColor = "rgba(245, 158, 11, 0.4)";
    bar.style.color = "#fcd34d";
  } else {
    bar.style.background = "rgba(91, 158, 166, 0.15)";
    bar.style.borderColor = "rgba(91, 158, 166, 0.35)";
    bar.style.color = "#b8e4e8";
  }
  bar.style.display = "flex";
}

function setPathDisplayMode(mode) {
  pathDisplayMode = mode;
  document.getElementById("btn-mode-select").style.borderColor = mode === 'selected' ? 'var(--accent)' : 'var(--border-light)';
  document.getElementById("btn-mode-all").style.borderColor = mode === 'all' ? 'var(--accent)' : 'var(--border-light)';
  if (lastState) render(lastState);
}

function tracePath(startId, nextHopMap) {
  const path = [];
  let cur = startId;
  const visited = new Set();
  while (cur && !visited.has(cur)) {
    path.push(cur);
    visited.add(cur);
    cur = nextHopMap[cur];
  }
  return path;
}

function render(state) {
  lastState = state;
  const svg = document.getElementById("floor");
  svg.innerHTML = "";

  const nodesById = {};
  state.nodes.forEach(n => nodesById[n.id] = n);
  lastNodesById = nodesById;

  // Detect Reroute Events for Immediate Tester Feedback
  if (Object.keys(prevNextHop).length > 0) {
    let rerouted = [];
    for (let nid in state.next_hop) {
      if (prevNextHop[nid] && prevNextHop[nid] !== state.next_hop[nid] && !nodesById[nid].is_exit) {
        rerouted.push(nid);
      }
    }
    if (rerouted.length > 0) {
      const sample = rerouted[0];
      const newPath = tracePath(sample, state.next_hop);
      const exitNode = newPath[newPath.length - 1];
      showFeedback(`⚡ Protocol Dynamic Reroute: Room ${rerouted.join(", ")} rerouted to ${exitNode}`, "info");
    }
  }
  prevNextHop = Object.assign({}, state.next_hop);

  const selectedPath = selected ? tracePath(selected, state.next_hop) : [];
  const selectedPathEdges = new Set();
  for (let i = 0; i < selectedPath.length - 1; i++) {
    selectedPathEdges.add(selectedPath[i] + "->" + selectedPath[i+1]);
    selectedPathEdges.add(tupleKey(selectedPath[i], selectedPath[i+1]));
  }
  const selectedPathNodes = new Set(selectedPath);

  // 1. Draw Base Corridors
  state.edges.forEach(e => {
    const a = nodesById[e.a], b = nodesById[e.b];
    const [ax, ay] = svgPos(a.x, a.y), [bx, by] = svgPos(b.x, b.y);

    const baseLine = document.createElementNS(NS, "line");
    baseLine.setAttribute("x1", ax); baseLine.setAttribute("y1", ay);
    baseLine.setAttribute("x2", bx); baseLine.setAttribute("y2", by);

    const worstHazard = Math.max(a.hazard, b.hazard);
    let cls = "edge-base";
    if (a.flame || b.flame) cls += " danger";
    else if (worstHazard > 0.4) cls += " warn";
    baseLine.setAttribute("class", cls);
    svg.appendChild(baseLine);
  });

  // 2. Draw Active Evacuation Flow Arrows
  state.edges.forEach(e => {
    const a = nodesById[e.a], b = nodesById[e.b];
    let src = null, dst = null;

    if (state.next_hop[e.a] === e.b) { src = a; dst = b; }
    else if (state.next_hop[e.b] === e.a) { src = b; dst = a; }

    if (!src || !dst) return;

    const [ax, ay] = svgPos(src.x, src.y);
    const [bx, by] = svgPos(dst.x, dst.y);
    const dirKey = src.id + "->" + dst.id;
    const undirectedKey = tupleKey(src.id, dst.id);

    const isSelectedEdge = selectedPathEdges.has(dirKey) || selectedPathEdges.has(undirectedKey);

    const flowLine = document.createElementNS(NS, "line");
    flowLine.setAttribute("x1", ax); flowLine.setAttribute("y1", ay);
    flowLine.setAttribute("x2", bx); flowLine.setAttribute("y2", by);

    if (pathDisplayMode === "selected") {
      if (isSelectedEdge) {
        flowLine.setAttribute("class", "edge-flow highlight");
        svg.appendChild(flowLine);
      } else {
        flowLine.setAttribute("class", "edge-flow dimmed");
        svg.appendChild(flowLine);
      }
    } else {
      if (isSelectedEdge) {
        flowLine.setAttribute("class", "edge-flow highlight");
      } else {
        flowLine.setAttribute("class", "edge-flow");
      }
      svg.appendChild(flowLine);
    }
  });

  // 3. Draw Room Nodes
  state.nodes.forEach(n => {
    const [cx, cy] = svgPos(n.x, n.y);
    const g = document.createElementNS(NS, "g");

    const isSelected = (selected === n.id);
    const isOnPath = selectedPathNodes.has(n.id);

    const rect = document.createElementNS(NS, "rect");
    rect.setAttribute("x", cx - 34); rect.setAttribute("y", cy - 26);
    rect.setAttribute("width", 68); rect.setAttribute("height", 52);

    let cls = "room-rect";
    if (n.is_exit) cls += " exit-rect";
    if (isSelected) cls += " selected";
    else if (isOnPath && !n.is_exit) cls += " on-path";
    else if (pathDisplayMode === "selected" && !isOnPath) cls += " dimmed";

    rect.setAttribute("class", cls);

    // Hazard-driven fill color on the zone itself
    if (!n.is_exit) {
      if (n.flame) {
        rect.style.fill = "#4a1810";
        rect.style.stroke = "#b83e2c";
        rect.style.strokeWidth = "2.5px";
        rect.style.animation = "pulse-danger 0.8s infinite ease-in-out";
      } else if (n.hazard > 0.4) {
        rect.style.fill = "#3d2810";
        rect.style.stroke = "#cc7a29";
        rect.style.strokeWidth = "2px";
      }
    }

    rect.onclick = () => selectRoom(n.id);
    g.appendChild(rect);

    // Room Text Label
    const label = document.createElementNS(NS, "text");
    label.setAttribute("x", cx); label.setAttribute("y", cy - 9);
    label.setAttribute("text-anchor", "middle");
    label.setAttribute("class", "room-label");
    label.textContent = n.is_exit ? `${n.id} (EXIT)` : n.id;
    g.appendChild(label);

    // Sensor Readout
    const readout = document.createElementNS(NS, "text");
    readout.setAttribute("x", cx); readout.setAttribute("y", cy + 8);
    readout.setAttribute("text-anchor", "middle");
    readout.setAttribute("class", "room-readout");
    readout.setAttribute("fill", n.flame ? "var(--danger)" : (n.hazard > 0.4 ? "var(--warn)" : "var(--text-muted)"));
    readout.textContent = `${n.temp_c}°C | ${Math.round(n.smoke_ppm)}PPM | 👥${n.occupancy}`;
    g.appendChild(readout);

    svg.appendChild(g);
  });

  updateInspector(state);
  updateMatrix(state);
}

function selectRoom(nid) {
  selected = nid;
  document.getElementById("sel-target-label").textContent = nid + (lastNodesById[nid]?.is_exit ? " (EXIT)" : "");
  if (lastState) render(lastState);
}

function updateInspector(state) {
  if (!selected || !lastNodesById[selected]) return;
  const n = lastNodesById[selected];

  document.getElementById("sel-node-id").textContent = n.id + (n.is_exit ? " (Exit Node)" : "");
  document.getElementById("sel-occupancy").textContent = n.is_exit ? "Exit Point (0)" : `${n.occupancy} Occupants ${n.occupancy > 5 ? '⚠️ (High Density Bottleneck)' : '(Normal)'}`;
  document.getElementById("sel-dist").textContent = state.dist[n.id] ? `${state.dist[n.id]} m` : "BLOCKED";
  document.getElementById("sel-sensors").textContent = `${n.temp_c}°C | ${Math.round(n.smoke_ppm)} PPM ${n.flame ? '🔥 FLAME' : ''}`;
  document.getElementById("sel-stale").textContent = n.stale ? "⚠️ STALE (Fallback Cache)" : "✓ Live Data";
  document.getElementById("sel-stale").style.color = n.stale ? "var(--warn)" : "var(--safe)";

  const path = tracePath(selected, state.next_hop);
  const targetExit = path[path.length - 1];
  document.getElementById("sel-target-exit").textContent = n.is_exit ? "Self (Exit)" : `${targetExit} (${targetExit === 'N00' ? 'Exit 1' : 'Exit 2'})`;

  const container = document.getElementById("sel-route-steps");
  container.innerHTML = "";
  path.forEach((hop, idx) => {
    const chip = document.createElement("span");
    chip.className = "chip" + (idx === 0 ? " start" : (idx === path.length - 1 ? " exit" : ""));
    chip.textContent = hop;
    container.appendChild(chip);

    if (idx < path.length - 1) {
      const arrow = document.createElement("span");
      arrow.className = "chip-arrow";
      arrow.textContent = "➔";
      container.appendChild(arrow);
    }
  });
}

function updateMatrix(state) {
  const tbody = document.getElementById("matrix-body");
  tbody.innerHTML = "";

  state.nodes.forEach(n => {
    const tr = document.createElement("tr");
    if (n.id === selected) tr.className = "active-row";
    tr.onclick = () => selectRoom(n.id);

    const path = tracePath(n.id, state.next_hop);
    const targetExit = path[path.length - 1];
    const distVal = state.dist[n.id];

    let status = '<span style="color:var(--safe)">SAFE</span>';
    if (n.flame) status = '<span style="color:var(--danger)">FLAME</span>';
    else if (n.hazard > 0.4) status = '<span style="color:var(--warn)">SMOKE</span>';
    else if (distVal === "BLOCKED") status = '<span style="color:var(--danger)">TRAPPED</span>';

    tr.innerHTML = `
      <td style="font-weight:600; color:${n.id===selected ? 'var(--accent)' : 'var(--text-main)'}">${n.id}</td>
      <td>${n.occupancy}</td>
      <td>${targetExit}</td>
      <td>${state.next_hop[n.id] || '—'}</td>
      <td>${path.join(' ➔ ')}</td>
      <td>${distVal} m</td>
      <td>${status}</td>
    `;
    tbody.appendChild(tr);
  });
}

let audioCtx = null;
function playAlarmSound() {
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(880, audioCtx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(440, audioCtx.currentTime + 0.3);
    gain.gain.setValueAtTime(0.15, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.3);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + 0.3);
  } catch (e) { console.error('Audio alert:', e); }
}

async function inject(scenario) {
  if (!selected) { alert("Select a target room first."); return; }
  if (lastNodesById[selected] && lastNodesById[selected].is_exit) { alert("Cannot inject hazards on exit nodes."); return; }

  showFeedback(`Applying ${scenario} on room ${selected}...`, scenario === 'flashover' ? 'danger' : 'warn');
  if (scenario === 'flashover' || scenario === 'slow_smolder') {
    playAlarmSound();
  }

  await fetch("/api/inject", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({node_id: selected, scenario})
  });
  await fetchState();
}

async function resetAll() {
  showFeedback("Floor reset executed. All hazards cleared.", "info");
  await fetch("/api/reset", {method: "POST"});
  document.getElementById("sel-target-label").textContent = selected;
  await fetchState();
}

async function runPreset(presetKey) {
  if (presetKey === 'clear_all') {
    await resetAll();
  } else if (presetKey === 'flashover_n01') {
    await resetAll();
    selectRoom('N01');
    await inject('flashover');
    showFeedback("Preset 2 Applied: Flashover at N01 (Exit 1 Blocked)", "danger");
  } else if (presetKey === 'flashover_n22') {
    await resetAll();
    selectRoom('N22');
    await inject('flashover');
    showFeedback("Preset 3 Applied: Flashover at N22 (Exit 2 Blocked)", "danger");
  } else if (presetKey === 'dual_trap') {
    await resetAll();
    await fetch("/api/inject", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({node_id: 'N01', scenario: 'flashover'})
    });
    await fetch("/api/inject", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({node_id: 'N22', scenario: 'flashover'})
    });
    await fetchState();
    showFeedback("Preset 4 Applied: Dual Flashover (N01 + N22 Blocked)", "danger");
  }
}

async function fetchState() {
  try {
    const r = await fetch("/api/state");
    const state = await r.json();
    render(state);

    document.getElementById("recompute-pill").textContent = `Latency: ${state.recompute_ms} ms`;
    document.getElementById("k-recompute").textContent = state.recompute_ms + " ms";
    document.getElementById("k-sent").textContent = state.mesh_stats.sent;
    document.getElementById("k-drop").textContent = state.mesh_stats.drop_pct + "%";
    document.getElementById("k-corrupt").textContent = state.mesh_stats.corrupt_pct + "%";

    const log = document.getElementById("log");
    log.innerHTML = state.event_log.map(l => {
      const cls = l.includes("INJECT") ? "inject" : (l.includes("CORRUPT") ? "corrupt" : "");
      return `<div class="${cls}">${l}</div>`;
    }).join("");
  } catch (e) {
    console.error(e);
  }
}

async function poll() {
  await fetchState();
  setTimeout(poll, 300);
}

poll();
