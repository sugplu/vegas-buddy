#!/usr/bin/env python3
"""Build data/road.js for the app from the corridor line, travel extras and researched content.

Inputs
  tools/route-full.json      corridor line (python3 tools/route.py)
  tools/extras.json          cameras, services, rest areas, exits, outline, elevation (python3 tools/extras.py)
  tools/images.json          photo credits per place id (python3 tools/images.py), optional; null = no photo
                             (a wrong photo is worse than none)
  tools/postcards.json       share headline templates (data key POSTCARDS) and optional postcard lines per place id
  content/v2/*.json          researched places, zones, trivia, one file per stretch: {segment, places[], zones[], trivia[]}.
                             Before reading them the build copies every *.json from CONTENT_SRC (the content agent's
                             folder, env VEGAS_CONTENT_SRC, default ~/Dominares/ship/vegas-buddy-content) into
                             content/v2/, when that folder exists. A file that does not parse is left out and named
                             in the report; the app builds and runs with no content at all.
  Kids text (Settings > Stories for kids): a place's `kids`, a story told to children in place of its text.
Output
  data/road.js               window.ROADDATA = {...}
  tools/build-report.txt     warnings worth a human look

Run: python3 tools/build.py
"""
import difflib, glob, hashlib, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "tools")
sys.path.insert(0, HERE)
from route import Projector  # noqa: E402

CATS = {"farm", "hist", "nature", "town", "stop", "odd"}
# States the app covers, south to north.
SCOPE = ["CA", "NV"]
NEIGHBORS = {"CA": {"NV", "AZ", "BN"}, "NV": {"CA", "AZ", "UT"}}
# What lies at each end of the covered road (the app reads these, never hard-coded names). I-15 starts at I-8 in
# San Diego; the app's road ends at the US-95 / I-11 interchange just north of downtown Las Vegas (tools/route.py).
ENDS = {
    "S": {"short": "San Diego", "long": "the south end of I-15 in San Diego"},
    "N": {"short": "Las Vegas", "long": "downtown Las Vegas"},
}
DEST_LIST = [  # (label, state, exit ref) used for "Where are you headed?"
    ("San Diego", "CA", "6B"), ("Escondido", "CA", "31"), ("Temecula", "CA", "58"), ("Lake Elsinore", "CA", "75"),
    ("Corona", "CA", "96"), ("Ontario", "CA", "109"), ("Rancho Cucamonga", "CA", "112"), ("Cajon Pass", "CA", "131"),
    ("Hesperia", "CA", "143"), ("Victorville", "CA", "150"), ("Barstow", "CA", "184"), ("Yermo", "CA", "191"),
    ("Baker", "CA", "246"), ("Mountain Pass", "CA", "281"), ("Primm", "NV", "1"), ("Jean", "NV", "12"),
    ("Las Vegas Strip", "NV", "38"), ("Downtown Las Vegas", "NV", "42B"),
]
# Where drivers from the Los Angeles area join I-15 (the freeways that meet it between Ontario and Devore). The app
# shows them as places to start from; `ref` is the I-15 exit.
JOINS = [
    {"name": "CA-91 (from Orange County and Riverside)", "short": "CA-91", "st": "CA", "ref": "96"},
    {"name": "CA-60 (from East Los Angeles and Pomona)", "short": "CA-60", "st": "CA", "ref": "106"},
    {"name": "I-10 (from Los Angeles)", "short": "I-10", "st": "CA", "ref": "109"},
    {"name": "CA-210 (from Pasadena)", "short": "CA-210", "st": "CA", "ref": "115"},
    {"name": "I-215 (from San Bernardino)", "short": "I-215", "st": "CA", "ref": "123"},
]

warn = []
REST_STATUS_DAYS = 7  # Caltrans statuses change within days: run tools/rest_status.py right before a release
                      # (js/data.js REST_STATUS_DAYS applies the same age in the app, from each row's `checked` date)
REST_STATUSES = {"closed", "partial", "truck_only"}
# A rest stop with no real name ("Water", a radiator-water turnout on the Grapevine, and two unnamed OpenStreetMap areas
# named "Rest area" by tools/extras.py) is left out of the app (3.0.7 road test: "the next rest area on this side is
# Water"). None of them is in Caltrans' rest area list (tools/rest_status.py); tools/guides.py JUNK_REST already left them
# off the web pages.
NAMELESS_REST = re.compile(r"^(water|rest area|services)$", re.I)


def load_optional(name):
    path = os.path.join(HERE, name)
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}


def rest_with_status(rows, today):
    """REST rows with the Caltrans status overrides of tools/rest-status.json applied (matched by name, side and mile)."""
    import datetime
    over = load_optional("rest-status.json").get("overrides", [])
    out = [dict(r) for r in rows]
    for o in over:
        if o.get("status") not in REST_STATUSES or not str(o.get("src", "")).startswith("https://"):
            warn.append(f"rest status ignored (needs a closed/partial/truck_only status and a source link): {o.get('name')}")
            continue
        try:
            age = (today - datetime.date.fromisoformat(o["checked"])).days
        except (KeyError, ValueError):
            age = None
        if age is None or age > REST_STATUS_DAYS:
            warn.append(f"rest status for {o.get('name')} is older than {REST_STATUS_DAYS} days ({o.get('checked')}): ignored, run tools/rest_status.py")
            continue
        if o.get("until") and str(o["until"]) < today.isoformat():
            continue  # Caltrans' reopening date has passed
        hit = [r for r in out if r["name"] == o["name"] and r.get("side") == o.get("side") and abs(r["m"] - o["m"]) < 0.5]
        if not hit:
            warn.append(f"rest status matches no rest area: {o.get('name')} mile {o.get('m')}")
        for r in hit:
            r["status"], r["src"], r["checked"] = o["status"], o["src"], o["checked"]   # the app stops trusting it after REST_STATUS_DAYS
            for k in ("since", "until"):
                if o.get(k):
                    r[k] = o[k]
    return out

# The content agent writes the stretch files here; build.py copies them into content/v2/ when the folder exists.
CONTENT_SRC = os.environ.get("VEGAS_CONTENT_SRC", os.path.expanduser("~/Dominares/ship/vegas-buddy-content"))


def copy_content():
    """Bring in the content agent's stretch files (CONTENT_SRC/*.json -> content/v2/). Only files that parse as a stretch
    ({places|zones|trivia}) are copied; a file that disappeared from CONTENT_SRC is removed here too, so content/v2/
    mirrors it."""
    dest_dir = os.path.join(ROOT, "content", "v2")
    os.makedirs(dest_dir, exist_ok=True)
    if not os.path.isdir(CONTENT_SRC):
        warn.append(f"no content folder at {CONTENT_SRC}: building with what is in content/v2/")
        return
    seen = set()
    for src in sorted(glob.glob(os.path.join(CONTENT_SRC, "*.json"))):
        name = os.path.basename(src)
        try:
            raw = open(src, encoding="utf-8").read()
            d = json.loads(raw)
            if not isinstance(d, dict) or not any(isinstance(d.get(k), list) for k in ("places", "zones", "trivia")):
                warn.append(f"not a stretch file, left out: {name}")
                continue
        except (OSError, ValueError) as e:
            warn.append(f"BAD JSON {name}: {e}")
            continue
        seen.add(name)
        dest = os.path.join(dest_dir, name)
        if not os.path.exists(dest) or open(dest, encoding="utf-8").read() != raw:
            write_safely(dest, raw)
            print(f"copied {name} from {CONTENT_SRC}", file=sys.stderr)
    for old in glob.glob(os.path.join(dest_dir, "*.json")):
        if os.path.basename(old) not in seen:
            os.remove(old)
            warn.append(f"removed content/v2/{os.path.basename(old)} (no longer in {CONTENT_SRC})")


def detour_of(p):
    """A place's "detour" {exit, road, dir, miles}, cleaned; None when it has none or it is unusable."""
    d = p.get("detour")
    if not isinstance(d, dict):
        return None
    try:
        miles = round(float(d.get("miles")), 1)
    except (TypeError, ValueError):
        miles = None
    q = {"exit": str(d.get("exit") or p.get("exit") or "").strip(), "road": str(d.get("road") or "").strip(),
         "dir": str(d.get("dir") or "").strip().lower()}
    if miles is not None and miles >= 0:
        q["miles"] = miles
    if not q["exit"]:
        warn.append(f"detour without an exit ({p.get('name')}): left as a plain place")
        return None
    return {k: v for k, v in q.items() if v not in ("", None)}


def src_hash(v):
    """The hash of the English a Spanish or kids field was written from (claude-power/jobs/i5_es_kids.py has the same one)."""
    if not isinstance(v, str):
        v = json.dumps(v, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(v.strip().encode("utf-8")).hexdigest()[:10]


def kids_current(p):
    """A place's kids stories (kids, kids_es) are used only while its text is the one they were written from (kids_src)."""
    ks = p.get("kids_src")
    if ks and ks != src_hash(p.get("text") or ""):
        warn.append(f"kids stories left out, the story changed since they were written: {p.get('name')} (write them again)")
        return False
    return True


def load_content_json(name):
    path = os.path.join(ROOT, "content", name)
    try:
        return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    except ValueError as e:
        warn.append(f"BAD JSON content/{name}: {e}")
        return {}


def write_safely(path, text):
    """The project sits on a network drive that sometimes stalls: one big write can time out (ETIMEDOUT).
    Write a temp file in 64 KB pieces, then swap it in, retrying a few times."""
    import time
    raw = text.encode("utf-8")
    for attempt in range(6):
        tmp = path + ".tmp"
        try:
            with open(tmp, "wb") as fh:
                for i in range(0, len(raw), 65536):
                    fh.write(raw[i:i + 65536])
            os.replace(tmp, path)
            return
        except OSError as e:
            if attempt == 5:
                raise
            print(f"writing {os.path.basename(path)} failed ({e}); retrying", file=sys.stderr)
            time.sleep(5 * (attempt + 1))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:48]


def simplify(line, tol_mi):
    """Douglas-Peucker on [m, lat, lon] (iterative), tolerance in miles."""
    keep = [False] * len(line)
    keep[0] = keep[-1] = True
    stack = [(0, len(line) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        la = line[a][1]
        kx, ky = 69.17 * math.cos(math.radians(la)), 69.0
        ax, ay = line[a][2] * kx, line[a][1] * ky
        bx, by = line[b][2] * kx, line[b][1] * ky
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1e-12
        dmax, idx = -1, a
        for i in range(a + 1, b):
            px, py = line[i][2] * kx, line[i][1] * ky
            d = abs(dx * (ay - py) - dy * (ax - px)) / L
            if d > dmax:
                dmax, idx = d, i
        if dmax > tol_mi:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(line, keep) if k]


def load_content():
    """Every stretch file in content/v2/ (copied from the content agent's folder by copy_content)."""
    files = sorted(glob.glob(os.path.join(ROOT, "content", "v2", "*.json")))
    places, zones, trivia = [], [], []
    for f in files:
        try:
            d = json.load(open(f, encoding="utf-8"))
        except ValueError as e:
            warn.append(f"BAD JSON {os.path.basename(f)}: {e}")
            continue
        for p in d.get("places") or []:
            if isinstance(p, dict):
                p["_file"] = os.path.basename(f)
                places.append(p)
        zones += [z for z in d.get("zones") or [] if isinstance(z, dict)]
        trivia += [t for t in d.get("trivia") or [] if isinstance(t, dict)]
    return places, zones, trivia, len(files)


def main():
    R = json.load(open(os.path.join(HERE, "route-full.json")))
    X = json.load(open(os.path.join(HERE, "extras.json")))
    states = [s for s in R["states"] if s["id"] in SCOPE]
    off = {s["id"]: s["from"] for s in states}
    end = states[-1]["to"]
    start = R["line"][0][0]   # the road's first mile (I-15 begins at I-8, near California exit 6, not at mile 0)
    line = [p for p in R["line"] if p[0] <= end + 1e-6]
    P = Projector([(p[1], p[2]) for p in line], [p[0] for p in line])
    out_of_scope = {"places": 0, "zones": 0, "trivia": 0}
    route = simplify(line, 0.012)  # ~20 m
    route = [[round(m, 2), round(a, 5), round(o, 5)] for m, a, o in route]

    exits_by = {(e[1], e[2]): e[0] for e in X["exits"]}

    def exit_m(st, ex):
        try:
            n = float(re.match(r"[\d.]+", str(ex)).group(0))
        except (AttributeError, TypeError):
            return None
        hit = exits_by.get((st, str(ex).upper()))
        return hit if hit is not None else off.get(st, 0) + n

    images = {}
    ip = os.path.join(HERE, "images.json")
    if os.path.exists(ip):
        images = json.load(open(ip))
    postcards = load_optional("postcards.json")
    pc_lines = postcards.get("lines", {})

    copy_content()
    raw, zones_raw, trivia_raw, nfiles = load_content()
    places = []
    for p in raw:
        st = (p.get("state") or "CA").upper()
        if st not in off:
            if st in NEIGHBORS:
                out_of_scope["places"] += 1
            else:
                warn.append(f"bad state {st}: {p.get('name')}")
            continue
        cat = p.get("cat") if p.get("cat") in CATS else "odd"
        m_exit = exit_m(st, p.get("exit"))
        lat, lon = p.get("lat"), p.get("lon")
        m, side, dist = m_exit, 0, None
        if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
            pr = P.project(lat, lon)
            if pr["val"] is None:
                warn.append(f"far from I-15 ({p.get('name')}, {p['_file']}): coords {lat},{lon}")
            else:
                dist = pr["dist"]
                side = pr["side"] if dist > 0.12 else 0
                if dist <= 4 or m_exit is None:
                    if m_exit is not None and abs(pr["val"] - m_exit) > 6:
                        warn.append(f"exit mismatch ({p.get('name')}, {p['_file']}): exit {st} {p.get('exit')} = mile {m_exit:.0f}, coords say {pr['val']:.0f}")
                    m = pr["val"]
        det = detour_of(p)
        if det and m_exit is not None:
            m = m_exit  # a turn-off: announced at its exit, wherever the place itself is
        if m is None:
            warn.append(f"no position ({p.get('name')}, {p['_file']})")
            continue
        # a place at the very start (an exit number below the road's first mile, or just past its last) is put on the
        # road, so it can be announced and stamped
        if m < start + 0.05 or m > end - 0.05:
            if m < start - 3 or m > end + 3:
                warn.append(f"off the ends of the road, left out ({p.get('name')}, {p['_file']}): mile {m:.1f}")
                continue
            m = min(max(m, start + 0.05), end - 0.05)
        vis = bool(p.get("visible")) and not det
        if vis and dist is not None and dist > 12 and cat != "nature":
            vis = False
        text = (p.get("text") or "").strip()
        if not text:
            continue
        pid = f"{st.lower()}{p.get('exit')}-{slug(p.get('name'))}"
        q = {
            "id": pid, "m": round(m, 2), "st": st, "ex": str(p.get("exit")), "name": p.get("name", "").strip(), "cat": cat,
            "side": side, "vis": vis, "text": text,
        }
        if dist is not None:
            q["off"] = round(dist, 1)
        kids_ok = kids_current(p)
        for k_in, k_out in (("more", "more"), ("spot", "spot"), ("months", "months"), ("src", "src"), ("src2", "src2"), ("wiki", "wiki"),
                            ("kids", "kids")):
            if p.get(k_in) and (k_in != "kids" or kids_ok):
                q[k_out] = p[k_in]
        if isinstance(lat, (int, float)):
            q["lat"], q["lon"] = round(lat, 5), round(lon, 5)
        if det:
            q["detour"] = det
        q["_file"] = p["_file"]
        places.append(q)

    for p in places:
        p.pop("_file", None)

    # de-duplicate: same slug, or near-identical names within 2 miles
    places.sort(key=lambda p: (p["m"], -len(p.get("more", ""))))
    kept = []
    for p in places:
        dup = None
        for k in kept[-40:]:
            if abs(k["m"] - p["m"]) > 3:
                continue
            a, b = slug(k["name"]), slug(p["name"])
            if a == b or difflib.SequenceMatcher(None, a, b).ratio() > 0.86:
                dup = k
                break
        if dup:
            better = p if (len(p.get("more", "")) + (50 if "lat" in p else 0)) > (len(dup.get("more", "")) + (50 if "lat" in dup else 0)) else dup
            if better is p:
                kept[kept.index(dup)] = p
            warn.append(f"duplicate dropped: '{(dup if better is p else p)['name']}' (kept '{better['name']}')")
            continue
        kept.append(p)
    places = sorted(kept, key=lambda p: p["m"])
    seen = {}
    for p in places:
        if p["id"] in seen:
            seen[p["id"]] += 1
            p["id"] += f"-{seen[p['id']]}"
        else:
            seen[p["id"]] = 1
        # a key that is there with null means "no photo": the wiki fallback must not bring one back
        im = images.get(p["id"]) if p["id"] in images else images.get(p.get("wiki") or "")
        if im:
            p["img"] = dict(im)
        pc = pc_lines.get(p["id"])
        if isinstance(pc, str) and 0 < len(pc) <= 60:
            p["pc"] = pc

    zones = []
    for z in zones_raw:
        st = (z.get("state") or "CA").upper()
        if st not in off:
            out_of_scope["zones"] += 1
            continue
        try:
            a = exit_m(st, z["from"])
            b = exit_m(st, z["to"])
        except KeyError:
            continue
        if a is None or b is None or b <= a:
            warn.append(f"bad zone {z.get('label')}: {z.get('from')}-{z.get('to')}")
            continue
        zz = {"from": round(a, 1), "to": round(b, 1), "label": z.get("label", "").strip(), "text": z.get("text", "").strip()}
        if z.get("seasons"):
            zz["seasons"] = {k: v for k, v in z["seasons"].items() if v}
        zones.append(zz)
    zones.sort(key=lambda z: z["from"])
    # close small gaps and trim overlaps
    for a, b in zip(zones, zones[1:]):
        if 0 < b["from"] - a["to"] <= 15:
            a["to"] = b["from"]
        elif b["from"] - a["to"] > 15:
            warn.append(f"zone gap {a['to']}-{b['from']}")
        elif b["from"] < a["to"]:
            a["to"] = b["from"]
    zones = [z for z in zones if z["to"] > z["from"]]

    trivia = []
    for t in trivia_raw:
        st = (t.get("state") or "CA").upper()
        if st not in off:
            out_of_scope["trivia"] += 1
            continue
        if not isinstance(t.get("answer"), int) or len(t.get("choices", [])) < 2 or t["answer"] >= len(t["choices"]):
            warn.append(f"bad trivia: {t.get('q')}")
            continue
        m = exit_m(st, t.get("exit"))
        if m is None:
            continue
        tq = {"m": round(m, 1), "q": t["q"], "choices": t["choices"], "answer": t["answer"], "why": t.get("why", ""), "src": t.get("src")}
        trivia.append(tq)

    dests = []
    for label, st, ref in DEST_LIST:
        if st not in off:
            continue
        m = exits_by.get((st, ref))
        if m is None:
            m = off[st] + float(ref)
        dests.append({"name": label, "m": round(min(max(m, start), end), 1)})
    joins = []
    for j in JOINS:
        # the interchange's first ramp: "106" matches 106, 106A, 106B (the lowest mile)
        ms = [mm for (st, ref), mm in exits_by.items() if st == j["st"] and re.match(rf"^{j['ref']}[A-D]?$", ref)]
        m = min(ms) if ms else None
        if m is None:
            warn.append(f"join without its exit in the data: {j['name']} (exit {j['ref']})")
            continue
        joins.append({"name": j["name"], "short": j["short"], "m": round(m, 1), "st": j["st"], "ref": j["ref"]})
    if any(out_of_scope.values()):
        warn.append("skipped outside SCOPE %s: %d places, %d zones, %d trivia" % (SCOPE, out_of_scope["places"], out_of_scope["zones"], out_of_scope["trivia"]))

    in_road = lambda m: m is not None and start - 0.5 <= m <= end + 0.5  # noqa: E731
    keep_outline = set(SCOPE).union(*(NEIGHBORS[s] for s in SCOPE))
    elev = (X.get("elev") or [])[: int(math.ceil(end)) + 1]
    version = __import__("datetime").date.today().isoformat()
    out = {
        "version": version,
        "scope": SCOPE,
        "ends": ENDS, "start": round(start, 3), "joins": joins,
        "states": states, "route": route, "places": places, "zones": zones, "trivia": trivia, "dests": dests,
        "exits": [e for e in X["exits"] if e[1] in off],
        "services": [s for s in X["services"] if s.get("st", "CA") in off],
        "rest": rest_with_status([r for r in X["rest"] if in_road(r.get("m")) and not NAMELESS_REST.match(str(r.get("name", "")).strip())],
                                 __import__("datetime").date.today()),
        "cams": [c for c in X["cams"] if in_road(c.get("m"))],
        "districts": X["districts"],
        "elev": elev, "passes": [p for p in X.get("passes", []) if in_road(p.get("m"))],
        "outline": [o for o in (X.get("outline") or []) if o.get("st") in keep_outline],
        "postcards": postcards.get("templates", {}),
    }
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    js = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    dest = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(ROOT, "data", "road.js")
    write_safely(dest, "// Generated by tools/build.py. Do not edit by hand.\nwindow.ROADDATA=" + js + ";\n")
    write_safely(os.path.join(HERE, "build-report.txt"), "\n".join(warn) + "\n")
    per_state = {s["id"]: sum(1 for p in places if p["st"] == s["id"]) for s in states}
    print(f"{nfiles} content files, scope {'+'.join(SCOPE)} ({start:.1f}-{end:.1f} mi): {len(places)} places {per_state}, {len(zones)} zones, {len(trivia)} trivia; "
          f"route {len(route)} pts; {len(out['cams'])} cams; {len(out['services'])} exits with services; {len(out['rest'])} rest areas; "
          f"{len(js) // 1024} KB; {len(warn)} warnings -> tools/build-report.txt")
    print(f"kids text {sum(1 for p in places if p.get('kids'))}; photos {sum(1 for p in places if p.get('img'))}")


if __name__ == "__main__":
    main()
