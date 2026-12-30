import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from scheduler import make_workload, scores, simulate

COLORS = {"LOOK": "#0f766e", "C-LOOK": "#d97706", "Adaptive": "#6d28d9"}
METRICS = ["Total seek", "Average wait", "Maximum wait", "Variance", "Std deviation"]

st.set_page_config(page_title="Smart Disk Scheduler", layout="wide")
st.title("Smart Disk Scheduler")
st.write("Compare LOOK, C-LOOK and an adaptive scheduler on the same request queue.")

with st.sidebar:
    st.header("Disk")
    disk_size = st.number_input("Number of cylinders", 10, 1_000_000, 200)
    head = st.number_input("Head start position", 0, disk_size - 1, disk_size // 4)
    direction = 1 if st.radio("Initial direction", ["Up", "Down"], horizontal=True) == "Up" else -1

    st.header("Requests")
    source = st.selectbox("Source", ["Generate", "Type a queue", "Upload CSV"])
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
    else:
        file = st.file_uploader("CSV columns: cylinder, arrival (optional)", type="csv")
        if file:
            try:
                df = pd.read_csv(file)
                arrivals = df["arrival"] if "arrival" in df else [0] * len(df)
                requests = [(int(c), int(a)) for c, a in zip(df["cylinder"], arrivals)]
            except (KeyError, ValueError):
                st.error("The file needs a numeric 'cylinder' column, with no empty cells.")

    st.header("Adaptive mode")
    weight = st.slider("Fairness importance", 0.0, 1.0, 0.5,
                       help="0 = only seek distance matters, 1 = only fairness matters.")
    window = st.slider("Recent requests to learn from", 2, 200, 20)

if not requests:
    st.info("Type a queue or upload a CSV in the sidebar to start.")
    st.stop()
if any(not 0 <= c < disk_size or a < 0 for c, a in requests):
    st.error(f"Cylinders must be 0 to {disk_size - 1}, and arrival times cannot be negative.")
    st.stop()

results = {name: simulate(requests, head, direction, name, weight, window) for name in COLORS}
score = scores(results, weight)
best = min(score, key=score.get)

st.subheader(f"Best for this queue: {best}")
if all(a == 0 for _, a in requests):
    st.caption("All requests are waiting at the start, so LOOK is never worse here. "
               "Increase the arrival gap to see where C-LOOK helps.")

for col, (name, r) in zip(st.columns(3), results.items()):
    col.metric(f"{name}: total seek (cylinders)", f"{r['Total seek']:,}")

table = pd.DataFrame({n: {m: r[m] for m in METRICS} | {"Score (lower is better)": score[n]}
                      for n, r in results.items()}).T
st.dataframe(table.style.format("{:,.2f}"), width="stretch")
st.download_button("Download results (CSV)", table.to_csv(), "results.csv")

path_tab, chart_tab, order_tab = st.tabs(["Head movement", "Metric comparison", "Service order"])
with path_tab:
    fig, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
    for ax, (name, r) in zip(axes, results.items()):
        ax.plot(r["path"], color=COLORS[name], marker="o", markersize=3)
        ax.set_title(name, loc="left")
        ax.set_ylabel("Cylinder")
        ax.set_ylim(-disk_size * 0.03, disk_size * 1.03)
        ax.grid(alpha=0.25)
    axes[-1].set_xlabel("Requests served")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
with chart_tab:
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.5))
    for ax, metric in zip(axes, METRICS[:4]):
        ax.bar(list(results), [r[metric] for r in results.values()], color=list(COLORS.values()))
        ax.set_title(metric)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
with order_tab:
    for name, r in results.items():
        st.markdown(f"**{name}**")
        st.code(" → ".join(map(str, [head] + r["order"])), language=None)
    picks = results["Adaptive"]["choices"]
    st.write(f"Adaptive chose LOOK {picks.count('LOOK')} times and C-LOOK {picks.count('C-LOOK')} times.")
