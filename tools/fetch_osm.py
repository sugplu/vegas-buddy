#!/usr/bin/env python3
"""Download the raw road data for I-15 (San Diego to Las Vegas) into tools/osm/, tools/live/ and tools/geo/.

Run once before tools/route.py (the downloads are not committed; see .gitignore):
  python3 tools/fetch_osm.py            # everything that is missing
  python3 tools/fetch_osm.py --force    # download again

Sources
  OpenStreetMap through the Overpass API (ODbL):
    tools/osm/rel-{ca,nv}.json      the northbound I-15 route relations (2211488 California, 2317122 Nevada), with geometry
    tools/osm/exits-{ca,nv}.json    motorway_junction nodes on the northbound relation + the ramps that leave them
    tools/osm/exits-{ca,nv}s.json   the same for the southbound relations (2211489, 2317123)
    tools/osm/poi-{ca,nv}.json      gas, EV chargers, food, lodging, rest areas within about 1.3 miles of I-15
    tools/osm/passes.json           named passes and summits beside I-15
  Caltrans CWWP2 (public feeds; California only, districts 11 and 8 carry I-15):
    tools/live/{cctv,cms,cc}-{08,11}.json
  Natural Earth 50m admin-1 (public domain):
    tools/geo/states.geojson
Nevada has no camera, sign or chain-control feed here: NDOT's 511 data needs a registered developer key.
"""
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "RoadGuideBuild/1.0"}
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
REL = {"ca": (2211488, 2211489), "nv": (2317122, 2317123)}  # (northbound, southbound)
# Nevada's relation runs on to Arizona; the app stops in Las Vegas, so only look this far north.
BOX = {"ca": "(32.6,-117.9,35.7,-115.3)", "nv": "(35.5,-115.6,36.35,-114.95)"}


def exits_q(rel, box):
    return f"""[out:json][timeout:180];
relation({rel});way(r){box}->.w;
node(w.w)["highway"="motorway_junction"]->.j;
way(bn.j)["highway"="motorway_link"]->.l;
(.j;.l;);out body;"""


def poi_q(rel, box):
    return f"""[out:json][timeout:600];
relation({rel});way(r){box}->.w;
(
  nwr(around.w:2100)["amenity"~"^(fuel|charging_station|fast_food|restaurant|cafe)$"];
  nwr(around.w:2100)["tourism"~"^(hotel|motel)$"];
  nwr(around.w:700)["highway"~"^(rest_area|services)$"];
);out center tags;"""


PASSES_Q = """[out:json][timeout:180];
(relation(2211488);relation(2317122););way(r)->.w;
(node(around.w:900)["mountain_pass"="yes"];node(around.w:900)["natural"="saddle"];);out body;"""


def jobs():
    out = []
    for st, (n, s) in REL.items():
        out.append((f"osm/rel-{st}.json", ("overpass", f"[out:json][timeout:180];relation({n});out geom;")))
        out.append((f"osm/exits-{st}.json", ("overpass", exits_q(n, BOX[st]))))
        out.append((f"osm/exits-{st}s.json", ("overpass", exits_q(s, BOX[st]))))
        out.append((f"osm/poi-{st}.json", ("overpass", poi_q(n, BOX[st]))))
    out.append(("osm/passes.json", ("overpass", PASSES_Q)))
    for d in ("08", "11"):
        for kind, name in (("cctv", "cctvStatus"), ("cms", "cmsStatus"), ("cc", "ccStatus")):
            out.append((f"live/{kind}-{d}.json", ("get", f"https://cwwp2.dot.ca.gov/data/d{int(d)}/{kind}/{name}D{d}.json")))
    out.append(("geo/states.geojson", ("get", "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_1_states_provinces.geojson")))
    return out


def fetch(kind, arg):
    """Downloads go through curl (Python's own client stalled on the Overpass servers from this Mac)."""
    last = None
    for attempt in range(5):
        if kind == "overpass":
            cmd = ["curl", "-sS", "-m", "660", "-A", UA["User-Agent"], "--data-urlencode", "data=" + arg, OVERPASS[attempt % len(OVERPASS)]]
        else:
            cmd = ["curl", "-sSL", "-m", "300", "-A", UA["User-Agent"], arg]
        r = subprocess.run(cmd, capture_output=True)
        raw = r.stdout
        if r.returncode == 0 and len(raw) > 200 and (kind != "overpass" or b'"elements"' in raw):
            return raw
        last = (r.stderr or raw[:200]).decode("utf-8", "replace").strip()
        print(f"  retry {attempt + 1}: {last[:200]}", file=sys.stderr, flush=True)
        time.sleep(8 + attempt * 10)
    raise SystemExit(f"download failed: {last}")


def main():
    force = "--force" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for rel, (kind, arg) in jobs():
        path = os.path.join(HERE, rel)
        if only and not any(o in rel for o in only):
            continue
        if os.path.exists(path) and os.path.getsize(path) > 200 and not force:
            print(f"have {rel}")
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        raw = fetch(kind, arg)
        open(path, "wb").write(raw)
        print(f"got  {rel} ({len(raw) // 1024} KB)", flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()
