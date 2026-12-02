#!/usr/bin/env python3
"""Build the I-15 corridor line (San Diego -> Las Vegas) from OpenStreetMap data in tools/osm/ (tools/fetch_osm.py).

"Corridor mile" (m) = miles along northbound I-15, calibrated so that inside each state it matches that state's
exit numbers. California's count from the south end of Route 15 at I-5 in San Diego (I-15 itself begins at I-8,
near exit 6), Nevada's from the California line. So m = the exit number in California, and the mile of the
state line + the Nevada exit number in Nevada.

Outputs:
  tools/route-full.json   {"states": [...], "line": [[m, lat, lon], ...]}   full resolution
  tools/exits.json        [{"st","ref","n","m","lat","lon","dest"}]

Run: python3 tools/route.py
"""
import heapq, json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
OSM = os.path.join(HERE, "osm")


def hv(a, b):
    R = 3958.8
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def chain_path(st, start_fn, goal_fn):
    """The northbound relation's ways as one line: the shortest path through them from start to goal (the ways are not
    always listed in order, and a relation can carry a short spur or a doubled way)."""
    r = json.load(open(os.path.join(OSM, f"rel-{st}.json")))["elements"][0]
    ways = [m for m in r["members"] if m["type"] == "way" and m.get("geometry")]
    K = lambda p: (round(p[0], 6), round(p[1], 6))
    adj, ends = {}, []
    for w in ways:
        g = [K((p["lat"], p["lon"])) for p in w["geometry"]]
        for a, b in zip(g, g[1:]):
            d = hv(a, b)
            adj.setdefault(a, []).append((b, d))
            adj.setdefault(b, []).append((a, d))
        ends += [g[0], g[-1]]
    ends = list(set(ends))
    for i, a in enumerate(ends):
        for b in ends[i + 1:]:
            d = hv(a, b)
            if 0 < d < 0.3:
                adj[a].append((b, d * 3))
                adj[b].append((a, d * 3))
    s = start_fn(adj)
    goal = goal_fn(adj)
    dist, prev, pq = {s: 0}, {}, [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == goal:
            break
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v], prev[v] = nd, u
                heapq.heappush(pq, (nd, v))
    if goal not in prev and goal != s:
        raise SystemExit(f"{st}: the relation's ways do not connect from {s} to {goal}")
    path = [goal]
    while path[-1] != s:
        path.append(prev[path[-1]])
    return path[::-1]


def cumulative(chain):
    out, acc = [0.0], 0.0
    for a, b in zip(chain, chain[1:]):
        acc += hv(a, b)
        out.append(acc)
    return out


class Projector:
    """Nearest point on a polyline, with a coarse grid index."""

    def __init__(self, pts, vals):
        self.pts, self.vals = pts, vals
        self.grid = {}
        for i in range(len(pts) - 1):
            for p in (pts[i], pts[i + 1]):
                self.grid.setdefault((int(p[0] * 10), int(p[1] * 10)), set()).add(i)

    def project(self, lat, lon):
        kx, ky = 69.17 * math.cos(math.radians(lat)), 69.0
        best = None
        ci, cj = int(lat * 10), int(lon * 10)
        for r in (1, 3, 8, 30):
            cand = set()
            for di in range(-r, r + 1):
                for dj in range(-r, r + 1):
                    cand |= self.grid.get((ci + di, cj + dj), set())
            if cand:
                break
        for i in cand:
            (a0, o0), (a1, o1) = self.pts[i], self.pts[i + 1]
            ax, ay = (o0 - lon) * kx, (a0 - lat) * ky
            dx, dy = (o1 - o0) * kx, (a1 - a0) * ky
            L = dx * dx + dy * dy or 1e-12
            t = max(0.0, min(1.0, -(ax * dx + ay * dy) / L))
            px, py = ax + t * dx, ay + t * dy
            d = math.hypot(px, py)
            if best is None or d < best[0]:
                # side: cross product of travel direction (northbound) with vector to the point
                cross = dx * (-py) - dy * (-px)
                best = (d, i, t, -1 if cross > 0 else 1)
        if best is None:  # nowhere near I-15
            return {"val": None, "dist": 1e9, "side": 0, "i": None}
        d, i, t, side = best
        val = self.vals[i] + t * (self.vals[i + 1] - self.vals[i])
        return {"val": val, "dist": d, "side": side, "i": i}


def load_exits(st, chain, proj):
    out = {}
    for f in (f"exits-{st}.json", f"exits-{st}s.json"):
        p = os.path.join(OSM, f)
        if not os.path.exists(p):
            continue
        els = json.load(open(p))["elements"]
        links = {}
        for w in els:
            if w["type"] == "way":
                links.setdefault(w["nodes"][0], []).append(w.get("tags", {}))
        for n in els:
            if n["type"] != "node":
                continue
            ref = (n.get("tags", {}).get("ref") or "").strip()
            m = re.match(r"^(\d+)([A-Da-d]?)$", ref.split(";")[0].strip())
            if not m:
                continue
            num = int(m.group(1))
            dests = []
            t = n.get("tags", {})
            if t.get("exit_to"):
                dests.append(t["exit_to"])
            for lt in links.get(n["id"], []):
                for k in ("destination:ref", "destination:street", "destination"):
                    if lt.get(k):
                        dests.append(lt[k].replace(";", ", "))
            pr = proj.project(n["lat"], n["lon"])
            if pr["dist"] > 0.6:
                continue  # junction belongs to another freeway's I-15 overlap or a mismatch
            key = ref.upper()
            e = out.setdefault(key, {"st": st.upper(), "ref": key, "n": num, "raw": [], "lat": n["lat"], "lon": n["lon"], "dest": []})
            e["raw"].append(pr["val"])
            for d in dests:
                if d not in e["dest"]:
                    e["dest"].append(d)
    exits = []
    for e in out.values():
        e["raw"] = sum(e["raw"]) / len(e["raw"])
        exits.append(e)
    return sorted(exits, key=lambda e: e["raw"])


def calibrate(exits, total_raw, zero_start=False):
    """Monotonic piecewise-linear map raw-distance -> exit-number mile, using the longest consistent run."""
    pts = sorted((e["raw"], e["n"]) for e in exits)
    # longest increasing subsequence on n (keeps anchors whose order agrees with geometry)
    n = len(pts)
    best, prev = [1] * n, [-1] * n
    for i in range(n):
        for j in range(i):
            if pts[j][1] < pts[i][1] and pts[j][0] < pts[i][0] and abs((pts[i][1] - pts[j][1]) - (pts[i][0] - pts[j][0])) < 3 + 0.08 * (pts[i][0] - pts[j][0]) and best[j] + 1 > best[i]:
                best[i], prev[i] = best[j] + 1, j
    i = max(range(n), key=lambda k: best[k])
    keep = []
    while i != -1:
        keep.append(pts[i])
        i = prev[i]
    keep = keep[::-1]
    # ends: slope 1 from the first/last anchor
    a = [(0.0, keep[0][1] - keep[0][0])] if keep[0][0] > 0 else []
    z = [(total_raw, keep[-1][1] + (total_raw - keep[-1][0]))]
    anchors = a + keep + z
    if anchors[0][1] < 0 or zero_start:
        anchors[0] = (0.0, 0.0)   # a state whose exit numbers start at its line (Nevada): mile 0 is the line itself

    def f(raw):
        for (r0, m0), (r1, m1) in zip(anchors, anchors[1:]):
            if raw <= r1:
                t = 0 if r1 == r0 else (raw - r0) / (r1 - r0)
                return m0 + t * (m1 - m0)
        return anchors[-1][1]

    return f, len(keep), len(pts)


# Where the app's road ends in Las Vegas: I-15 at the US-95 / I-11 interchange (the "Spaghetti Bowl"), just north of
# downtown. The Nevada relation runs on to Arizona; the line is cut at the point of I-15 nearest to this.
NORTH_END = (36.1722, -115.1568)
CUT_AFTER = 1.0   # miles of road kept past NORTH_END while calibrating, so the last exits have their numbers


def main():
    ca = chain_path("ca", lambda adj: min(adj, key=lambda p: p[0]), lambda adj: max(adj, key=lambda p: p[0]))
    nv_all = chain_path("nv", lambda adj: min(adj, key=lambda p: hv(p, ca[-1])), lambda adj: max(adj, key=lambda p: p[0]))
    raw_all = cumulative(nv_all)
    k_end = min(range(len(nv_all)), key=lambda i: hv(nv_all[i], NORTH_END))
    if hv(nv_all[k_end], NORTH_END) > 0.5:
        raise SystemExit(f"NORTH_END is {hv(nv_all[k_end], NORTH_END):.2f} mi from I-15: check its coordinates")
    k_cal = max(i for i in range(len(nv_all)) if raw_all[i] <= raw_all[k_end] + CUT_AFTER)
    chains = {"ca": ca, "nv": nv_all[: k_cal + 1]}
    cut_raw = {"nv": raw_all[k_end]}
    names = {"ca": "California", "nv": "Nevada"}
    line, states, all_exits, offset = [], [], [], 0.0
    for st in ("ca", "nv"):
        chain = chains[st]
        raw = cumulative(chain)
        proj = Projector(chain, raw)
        exits = load_exits(st, chain, proj)
        f, used, total = calibrate(exits, raw[-1], zero_start=(st != "ca"))
        local = [f(r) for r in raw]
        for k in range(1, len(local)):   # force increasing
            if local[k] < local[k - 1]:
                local[k] = local[k - 1]
        end_raw = cut_raw.get(st, raw[-1])
        end_local = f(end_raw)
        start_m = offset + local[0]
        for (lat, lon), lm, r in zip(chain, local, raw):
            if r > end_raw + 1e-9:
                break
            m = offset + lm
            if line and abs(line[-1][1] - lat) < 1e-7 and abs(line[-1][2] - lon) < 1e-7:
                continue
            line.append([round(m, 3), round(lat, 6), round(lon, 6)])
        kept = []
        for e in exits:
            if e["raw"] > end_raw + 0.05:
                continue   # past the end of the app's road
            e["m"] = round(offset + f(e["raw"]), 2)
            e["local"] = round(f(e["raw"]), 2)
            del e["raw"]
            kept.append(e)
        all_exits += kept
        states.append({"id": st.upper(), "name": names[st], "from": round(offset if st != "ca" else start_m, 3),
                       "to": round(offset + end_local, 3), "exitMax": max(e["n"] for e in kept)})
        print(f"{st}: {len(chain)} pts, {raw[-1]:.1f} geo mi, local {local[0]:.2f} to {end_local:.2f}, exits {len(kept)} ({used}/{total} used as anchors)")
        offset += end_local
    # California's exit numbers count from the south end of State Route 15 at I-5; I-15 itself starts at I-8, a few
    # miles up, so the line's first mile is not 0. "from" of the first state stays 0 for the exit arithmetic
    # (corridor mile = California exit number); "start" is where the road really begins.
    states[0]["start"] = states[0]["from"]
    states[0]["from"] = 0.0
    json.dump({"states": states, "line": line}, open(os.path.join(HERE, "route-full.json"), "w"), separators=(",", ":"))
    json.dump(all_exits, open(os.path.join(HERE, "exits.json"), "w"), ensure_ascii=False, indent=0)
    print("states", states)
    print("first point", line[0], "last point", line[-1], "line pts", len(line), "exits", len(all_exits))


if __name__ == "__main__":
    main()
