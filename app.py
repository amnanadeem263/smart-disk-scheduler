import json

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from scheduler import make_workload, scores, simulate

COLORS = {"LOOK": "#0f766e", "C-LOOK": "#d97706", "Adaptive": "#6d28d9"}
METRICS = ["Total seek", "Average wait", "Maximum wait", "Variance", "Std deviation"]

st.set_page_config(page_title="Smart Disk Scheduler", page_icon="💽", layout="wide")
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
st.markdown("""<style>
.banner {background:#12343b; color:#fff; padding:1.6rem 2rem; border-radius:14px; margin-bottom:1.2rem}
.banner h1 {color:#fff; margin:0; padding:0; font-size:2rem}
.banner p {margin:.4rem 0 0; color:#cfe3e1}
.card {border:1px solid rgba(128,128,128,.3); border-top:6px solid var(--c); border-radius:10px;
       padding:1rem 1.2rem; margin-bottom:1rem}
.card.best {background:rgba(15,118,110,.10); border-color:var(--c)}
.card h3 {margin:0; padding:0; font-size:1.1rem}
.card .big {font-size:2.2rem; font-weight:700; color:var(--c)}
.card div {line-height:1.7}
</style>
<div class="banner"><h1>Smart Disk Scheduler</h1>
<p>Compare LOOK, C-LOOK and an adaptive scheduler on the same request queue.</p></div>""",
            unsafe_allow_html=True)

with st.expander("How it works (read this first)"):
    st.markdown("""
- The disk is a line of numbered cylinders. A moving head must travel to each requested one.
- **LOOK** serves requests in one direction, then turns back and serves the rest.
- **C-LOOK** serves in one direction, jumps to the farthest waiting request, then continues the same way.
- **Adaptive** tests both on recent requests at the end of each sweep and picks one.

**Steps:** choose your requests in the sidebar, read the result cards, then open Animation.
""")

with st.sidebar:
    st.header("Disk")
    disk_size = st.number_input("Number of cylinders", 10, 1_000_000, 200)
    head = st.number_input("Head start position", 0, disk_size - 1, disk_size // 4)
    direction = 1 if st.radio("Initial direction", ["Up", "Down"], horizontal=True) == "Up" else -1

    st.header("Requests")
    source = st.selectbox("Source", ["Generate", "Type a queue"])
    requests = []
    if source == "Generate":
        kind = st.selectbox("Workload", ["Random", "Clustered", "Edge-heavy"])
        count = st.slider("Number of requests", 2, 500, 50)
        gap = st.slider("Average gap between arrivals", 0, 200, 0,
                        help="0 means all requests are waiting at the start.")
        seed = st.number_input("Random seed", 0, 999999, 1)
        requests = make_workload(kind, count, disk_size, gap, seed)
    elif source == "Type a queue":
        text = st.text_area("Cylinders, separated by commas", placeholder="for example: 40, 10, 90")
        try:
            requests = [(int(x), 0) for x in text.replace("\n", ",").split(",") if x.strip()]
        except ValueError:
            st.error("Use whole numbers separated by commas.")

    st.header("Adaptive mode")
    weight = st.slider("Fairness importance", 0.0, 1.0, 0.5,
                       help="0 = only seek distance matters, 1 = only fairness matters.")
    window = st.slider("Recent requests to learn from", 2, 200, 20)

if not requests:
    st.info("Type a queue in the sidebar to start.")
    st.stop()
if any(not 0 <= c < disk_size or a < 0 for c, a in requests):
    st.error(f"Cylinders must be 0 to {disk_size - 1}, and arrival times cannot be negative.")
    st.stop()

results = {name: simulate(requests, head, direction, name, weight, window) for name in COLORS}
score = scores(results, weight)
best = min(score, key=score.get)

st.success(f"**Best for this queue: {best}**")
if all(a == 0 for _, a in requests):
    st.caption("All requests are waiting at the start, so LOOK is never worse here. "
               "Increase the arrival gap to see where C-LOOK helps.")

seek = {n: r["Total seek"] for n, r in results.items()}
gap_c = seek["C-LOOK"] - seek["LOOK"]
st.write(f"In this run C-LOOK moved the head {abs(gap_c):,} cylinders "
         f"{'more' if gap_c >= 0 else 'less'} than LOOK. {best} has the best combined score for "
         f"movement and fairness (fairness importance: {weight:.0%}).")

for col, (name, r) in zip(st.columns(3), results.items()):
    tag = " (best)" if name == best else ""
    col.markdown(f"""<div class="card{' best' if tag else ''}" style="--c:{COLORS[name]}">
<h3>{name}{tag}</h3><div class="big">{r['Total seek']:,}</div><div>cylinders of total seek</div>
<div>Average wait: <b>{r['Average wait']:,.1f}</b></div>
<div>Maximum wait: <b>{r['Maximum wait']:,}</b></div>
<div>Std deviation: <b>{r['Std deviation']:,.1f}</b></div></div>""", unsafe_allow_html=True)

table = pd.DataFrame({n: {m: r[m] for m in METRICS} | {"Score (lower is better)": score[n]}
                      for n, r in results.items()}).T
st.dataframe(table.style.format("{:,.2f}").highlight_min(color="rgba(15,118,110,.25)"), width="stretch")
st.caption("Total seek: distance the head travelled. Wait: head movement that passed before a "
           "request was served. Std deviation: how uneven the waits are. Lower is better for all.")
st.download_button("Download results (CSV)", table.to_csv(), "results.csv")

anim_tab, path_tab, chart_tab, order_tab = st.tabs(["Animation", "Head movement", "Metric comparison", "Service order"])
with path_tab:
    fig, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
    for ax, (name, r) in zip(axes, results.items()):
        ax.plot(r["path"], color=COLORS[name], marker="o", markersize=3)
        ax.set_title(name, loc="left")
        ax.set_ylabel("Cylinder")
        ax.set_ylim(-disk_size * 0.03, disk_size * 1.03)
        ax.grid(alpha=0.25)
        ax.fill_between(range(len(r["path"])), r["path"], color=COLORS[name], alpha=0.08)
    axes[-1].set_xlabel("Requests served")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
with chart_tab:
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.5))
    for ax, metric in zip(axes, METRICS[:4]):
        ax.bar(list(results), [r[metric] for r in results.values()], color=list(COLORS.values()))
        ax.set_title(metric)
        ax.bar_label(ax.containers[0], fmt="{:,.0f}")
        ax.margins(y=0.15)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
with order_tab:
    for name, r in results.items():
        st.markdown(f"**{name}**")
        st.code(" → ".join(map(str, [head] + r["order"])), language=None)
    picks = results["Adaptive"]["choices"]
    st.write(f"Adaptive chose LOOK {picks.count('LOOK')} times and C-LOOK {picks.count('C-LOOK')} times.")

ANIMATION = """
<div style="font-family:sans-serif;background:#fff;color:#12343b;padding:10px;border-radius:10px">
Algorithm <select id="algo"></select> <button id="play">Play</button> <button id="reset">Restart</button>
 Speed <input id="speed" type="range" min="0.5" max="20" step="0.5" value="1">
<canvas id="c" style="width:100%;height:600px"></canvas></div>
<script>
const D = __DATA__, c = document.getElementById("c"), g = c.getContext("2d");
const play = document.getElementById("play");
const steps = D.runs[0].path.length - 1;
let p = 0, on = false, last = null;
const sel = document.getElementById("algo");
D.runs.forEach((r, i) => sel.add(new Option(r.name, i)));
sel.onchange = () => { p = 0; on = false; play.textContent = "Play"; };
function draw() {
  const W = c.width = c.clientWidth; c.height = 600;
  const run = D.runs[+sel.value], path = run.path;
  const k = Math.min(Math.floor(p), steps), f = k < steps ? p - k : 0;
  const X = v => 50 + v / (D.size - 1) * (W - 90), Y = j => 130 + j / steps * 420;
  const jump = j => run.name === "C-LOOK" && (path[j + 1] - path[j]) * D.dir < 0;
  const line = (a, b, d, e) => { g.beginPath(); g.moveTo(a, b); g.lineTo(d, e); g.stroke(); };
  const dot = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
  g.textAlign = "center"; g.font = "12px sans-serif"; g.lineWidth = 1; g.strokeStyle = "#d0d7de";
  for (let q = 0; q <= 8; q++) {
    const v = Math.round((D.size - 1) * q / 8);
    line(X(v), 115, X(v), 550); g.fillStyle = "#6e7781"; g.fillText(v, X(v), 108);
  }
  g.fillStyle = "#f6f8fa"; g.fillRect(X(0), 54, X(D.size - 1) - X(0), 16);
  g.strokeStyle = "#6e7781"; g.strokeRect(X(0), 54, X(D.size - 1) - X(0), 16);
  g.lineWidth = 2;
  path.slice(1).forEach((v, j) => {
    g.strokeStyle = j < k ? "#2da44e" : "#6e7781"; line(X(v), 54, X(v), 70);
  });
  let cur = path[0], moved = 0;
  for (let j = 0; j <= Math.min(k, steps - 1); j++) {
    const part = j < k ? 1 : f, a = path[j];
    cur = a + (path[j + 1] - a) * part;
    moved += Math.abs(cur - a);
    g.strokeStyle = jump(j) ? "#fb8500" : run.color; g.setLineDash(jump(j) ? [7, 5] : []);
    line(X(a), Y(j), X(cur), Y(j + part)); g.setLineDash([]);
    if (part === 1) {
      g.fillStyle = run.color; dot(X(path[j + 1]), Y(j + 1), 4);
      if (steps <= 25) g.fillText(path[j + 1], X(path[j + 1]) + 18, Y(j + 1) + 4);
    }
  }
  if (k >= steps) cur = path[steps];
  g.fillStyle = "#000"; dot(X(path[0]), Y(0), 5); g.fillText("start " + path[0], X(path[0]), Y(0) - 8);
  g.fillStyle = "#ffd33d"; dot(X(cur), Y(k + f), 8); g.strokeStyle = "#000"; g.stroke();
  g.fillStyle = "#d1242f"; g.beginPath();
  g.moveTo(X(cur) - 8, 36); g.lineTo(X(cur) + 8, 36); g.lineTo(X(cur), 54); g.fill();
  g.fillText(Math.round(cur), X(cur), 86);
  g.fillStyle = "#12343b"; g.font = "bold 14px sans-serif";
  g.fillText(run.name + ": served " + k + " of " + steps + ", head moved " + Math.round(moved), W / 2, 18);
  g.font = "12px sans-serif";
  g.fillText("Across: cylinder number. Down: each step. Orange dashed line: C-LOOK jump.", W / 2, 580);
}
function tick(t) {
  if (on && last !== null) p = Math.min(steps, p + (t - last) / 1000 * document.getElementById("speed").value);
  last = t;
  if (p >= steps) { on = false; play.textContent = "Play"; }
  draw(); requestAnimationFrame(tick);
}
play.onclick = () => { if (p >= steps) p = 0; on = !on; play.textContent = on ? "Pause" : "Play"; };
document.getElementById("reset").onclick = () => { p = 0; on = false; play.textContent = "Play"; };
requestAnimationFrame(tick);
</script>
"""

with anim_tab:
    st.write("Choose an algorithm, then press Play to follow the disk head.")
    data = {"size": disk_size, "dir": direction, "runs": [{"name": n, "color": COLORS[n], "path": r["path"]}
                                        for n, r in results.items()]}
    st.iframe(ANIMATION.replace("__DATA__", json.dumps(data)), height=670)
