"""LOOK, C-LOOK and Adaptive disk scheduling. Time unit = one cylinder of head movement."""
import random
from statistics import mean, pstdev, pvariance


def simulate(requests, head, direction, algo, weight=0.5, window=20):
    """requests: list of (cylinder, arrival_time). direction: +1 up, -1 down."""
    pending = sorted(requests, key=lambda r: r[1])   # not yet served
    history = list(pending)
    t, seek, waits, order, path, choices = 0, 0, [], [], [head], []
    while pending:
        ready = [r for r in pending if r[1] <= t]
        if not ready:                                # disk idle until next arrival
            t = pending[0][1]
            continue
        ahead = [r for r in ready if (r[0] - head) * direction >= 0]
        if ahead:
            target = min(ahead, key=lambda r: abs(r[0] - head))
        else:                                        # end of sweep
            use = algo
            if algo == "Adaptive":                   # learn only from requests seen so far
                seen = [r for r in history if r[1] <= t][-window:]
                use = choose(seen, head, direction, weight)
                choices.append(use)
            if use == "LOOK":
                direction = -direction               # reverse
                continue
            # C-LOOK: jump to the farthest request behind, keep direction
            target = min(ready, key=lambda r: r[0] * direction)
        move = abs(target[0] - head)
        t += move
        seek += move
        head = target[0]
        waits.append(t - target[1])
        order.append(head)
        path.append(head)
        pending.remove(target)
    return {"order": order, "path": path, "choices": choices, "Total seek": seek,
            "Average wait": mean(waits), "Maximum wait": max(waits),
            "Variance": pvariance(waits), "Std deviation": pstdev(waits)}


def scores(results, weight):
    """Lower is better. weight = importance of fairness (0 to 1)."""
    top_seek = max(r["Total seek"] for r in results.values()) or 1
    top_std = max(r["Std deviation"] for r in results.values()) or 1
    return {name: (1 - weight) * r["Total seek"] / top_seek
            + weight * r["Std deviation"] / top_std for name, r in results.items()}


def choose(requests, head, direction, weight):
    start = min(a for _, a in requests)
    trace = [(c, a - start) for c, a in requests]
    res = {n: simulate(trace, head, direction, n) for n in ("LOOK", "C-LOOK")}
    s = scores(res, weight)
    return min(s, key=s.get)                         # tie goes to LOOK


def make_workload(kind, count, disk_size, mean_gap, seed):
    rng = random.Random(seed)
    top = disk_size - 1
    centres = [rng.randint(0, top) for _ in range(3)]

    def cylinder():
        if kind == "Clustered":
            value = rng.gauss(rng.choice(centres), disk_size * 0.04)
        elif kind == "Edge-heavy":
            edge = disk_size * 0.1
            value = rng.uniform(0, edge) if rng.random() < 0.5 else rng.uniform(top - edge, top)
        else:
            value = rng.randint(0, top)
        return min(top, max(0, round(value)))

    requests, t = [], 0.0
    for _ in range(count):
        requests.append((cylinder(), round(t)))
        if mean_gap:
            t += rng.expovariate(1 / mean_gap)
    return requests
