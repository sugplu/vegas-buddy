# Vegas Buddy

A narrated road-trip buddy for Interstate 15 from San Diego to Las Vegas, both ways. It follows you by GPS and
speaks up before each landmark ("In about 2 miles, on your right: ..."), with a longer story for each one, the
landscape as it changes, the hills ahead, gas, food and rest areas, games for passengers and a trip passport.
Drivers from the Los Angeles area join I-15 near Ontario and Rancho Cucamonga (I-10, CA-60, CA-210); the first screen
asks "Where do you get on?" so nothing assumes the trip starts in San Diego.

Made by Dominares. Free, no account, no ads, no analytics or tracking scripts, no cookies. Trips, stamps and settings
stay on the phone. What does leave it is listed in [`privacy.html`](privacy.html).

**Status (2026-12-23): live.** The web app is at https://vegas.dominares.org (this repo's `main`, through GitHub Pages and
the `vegas-buddy` Worker). The iPhone app is on the App Store since 2026-12-02:
https://apps.apple.com/us/app/vegas-buddy-i-15-road-guide/id6841833735

Vegas Buddy 1.0.0 is a fork of I-5 Buddy 3.1.7 (the first commit of this repo is the untouched fork, so
`git diff 405ab8d` shows everything that changed). The engine is described in [ARCHITECTURE.md](ARCHITECTURE.md),
which starts with the list of what is different here.

## The road

- I-15 from its south end at I-8 in San Diego to the US-95 / I-11 interchange (the "Spaghetti Bowl") just north of
  downtown Las Vegas: about 333 miles, California then Nevada.
- "Corridor mile" = the exit number. California's exit numbers count from the south end of State Route 15 at I-5, so
  I-15 itself starts near mile 6 (`data.MIN_M`), and the state line is at mile 295.85. In Nevada the mile is 295.85 +
  the Nevada exit number; the road ends at Nevada exit 42 (`data.MAX_M`, about 338.2).
- The app never hard-codes any of that: ends (`ENDS`), length (`LEN_M`), states (`STATES`), where Los Angeles drivers
  get on (`JOINS`) and regions all come from `data/road.js`.

## Layout

| Path | What it is |
| --- | --- |
| `index.html`, `app.css`, `js/`, `css/`, `i18n/en.json` | The app. Plain HTML/CSS/ES modules, no build step, no dependencies. Every word is a key in `i18n/en.json` (English only in 1.0; change single keys with `python3 tools/i18n_set.py key "words"`). |
| `data/road.js` | Generated road data (`window.ROADDATA`): line, places, zones, trivia, exits, services, rest areas, cameras, elevation, map outline. Never edit; run the build. |
| `content/v2/*.json` | The stretch files (`i15-1.json` ...), copied in by the build from the content folder (below). |
| `img/`, `tools/images.json` | Landmark photos from Wikimedia Commons and their credits (`tools/images.py`). |
| `privacy.html`, `support.html`, `get/index.html` | The privacy notice, the help page, and the one link to share (`/get`). |
| `sw.js`, `manifest.webmanifest`, `icons/`, `fonts/` | Offline support, install info, the logo (`icons/app-icon.svg`, original art) and the icons made from it. |
| `vendor/maplibre/` | MapLibre GL JS for the 3D map, loaded only when 3D is opened. |
| `tools/` | Data pipeline and tests. |

## Data pipeline

```sh
python3 tools/fetch_osm.py        # raw downloads into tools/osm, tools/live, tools/geo (not committed; Overpass can be slow)
python3 tools/route.py            # -> tools/route-full.json, tools/exits.json (the line, calibrated to exit numbers)
python3 tools/extras.py           # -> tools/extras.json (cameras, services by exit, rest areas, outline; --elevation refetches elevation)
python3 tools/build.py            # -> data/road.js (+ tools/build-report.txt with warnings)
python3 tools/images.py           # -> img/*.jpg + tools/images.json (then run build.py again)
python3 tools/lint_content.py     # content rules
```

Sources: the road line, exits, services and rest areas are OpenStreetMap (ODbL) through the Overpass API: the
northbound I-15 route relations 2211488 (California) and 2317122 (Nevada), with the southbound ones for exit
names. Cameras, message signs and chain-control points are Caltrans CWWP2 feeds for districts 11 and 8 (California
only). Elevation is SRTM through OpenTopoData, one sample per mile. State outlines are Natural Earth.

**Content** is written by a separate content step into `~/Dominares/ship/vegas-buddy-content/` (override with env
`VEGAS_CONTENT_SRC`) in the engine's schema: files `{segment, places[], zones[], trivia[]}`, places with `state`, `exit`,
`lat`, `lon`, `name`, `cat`, `visible`, `text`, `more`, `spot`, `months`, `wiki`, `src`, `src2`. `tools/build.py` copies
every stretch file that parses into `content/v2/` and builds from there; with no content at all the app still runs
(the road, exits, services, hills and games without place stories).

**Checked geometry** (`tools/test.html`, "geometry" in the suite): 16 real places from San Diego to Las Vegas land on
their exit numbers, six places off the road come out off the road, the line is 287 miles long in California
(Caltrans says 287.26) and 43 in Nevada, and Cajon Summit, Halloran Summit and Mountain Pass have their heights.

## The look

Desert night: deep indigo, a purple marquee for the sign board with a pink neon edge, warm amber for actions. The
day theme is warm sand with the same sign. All colors are tokens at the top of `app.css` (`--bg`, `--sign`, `--accent`,
`--neon`, `--st-ca`, `--st-nv` ...); `css/<module>.css` use tokens only.

The logo is one drawing, `icons/app-icon.svg` ("Neon Road": a road in pink neon running to an amber neon sun). It is
original art: no route shield (the Interstate shield is a registered trademark), no casino names, no city sign.
`python3 tools/icons.py` makes every icon from it. The link preview picture `icons/og-1200x630.png` is a 1200 x 630
headless screenshot of `tools/og-image.html`. Then bump `VERSION` in `sw.js`. (The engine's install screenshots in the
manifest were I-5 pictures and are gone; add new ones when wanted.)

## Voice

1.0 speaks with the device's own voice (`js/voice.js`, `RECORDED = false`): nothing is downloaded in order to talk.
I-5 Buddy plays a recorded voice ("Asteria", Deepgram Aura-2 on Cloudflare Workers AI) and the player for that is
still here. Recording a set for Vegas Buddy would take:

1. `python3 tools/voice/collect.py`: lists every unit the app can say (landmarks at every distance and side, stories,
   zones, games, navigation phrases) into `tools/voice/units.json`, silently in headless Chrome.
2. `tools/voice/make.py` on the Pro with the local sampler running (`npx wrangler dev` in a folder with make.py's
   sampler; it records only missing clips into `voice/asteria/`). I-5 Buddy's 8,241 units cost about $15 once; this
   road has about a third of the landmarks.
3. `tools/voice/check.py`: every clip heard back by Whisper; re-take what is heard wrong.
4. Set `RECORDED = true` in `js/voice.js`, update privacy.html (it says there is no recorded voice), bump `VERSION`.

It costs money and needs Joseph's ear and go, so it was not done.

## Live road info

Opt-in. Weather forecasts and warnings come from the National Weather Service for the whole road. Crashes, closures,
chain controls, freeway signs and cameras are California only (CHP and Caltrans). **Nevada has none**: NDOT's 511
data needs a registered developer key, so in Nevada the app says on screen that it has no Nevada traffic, signs or
cameras, and never "no crashes reported".

The traffic, chains, feedback and place-search requests go to `/api/...` on vegas.dominares.org. That server is a
separate Cloudflare Worker, `~/Dominares/ship/vegas-buddy-worker` (forked from I-5 Buddy's, 44 tests pass, **not
deployed**). Until it is, those requests fail quietly: weather still works, traffic says it is not available, Send
feedback says it could not send, Where to? only finds the app's own places.

## Tests

```sh
python3 tools/run_tests.py                 # every test page in headless Chrome (serves the repo itself)
python3 tools/run_tests.py --only geometry # one of them
python3 tools/run_tests.py -j 4            # four pages at a time
```

Silent: Chrome runs muted with no audio output, every test page sets `window.__BUDDY_SILENT__` and loads the app with
`?silent=1` (js/voice.js then uses a fake speech engine that records what would be said), and the runner refuses to
run a page without that hook.

When you change any app file, bump `VERSION` in `sw.js` so installed phones pick up the update.

## What was removed from the engine, and what is not done

- Removed: Spanish, the California missions, Ask Buddy's written answers, the recorded voice, Universal Links, the town / drive / rest-area / Grapevine / sponsor pages, the
  sitemap, the Android (Google Play) wording.
- Not done: Nevada traffic, cameras and signs; recorded voice; a first-screen "Hear the story" preview (no place
  picked: `main.js` `previewPlace`); kids stories (no `kids` text in the content yet; the setting stays and falls back
  to the normal story); postcard lines per place; rest-area closure status (I-5 Buddy's `tools/rest_status.py` read
  Caltrans QuickMap; not ported); a real drive on I-15 with the app.

## Going live (done; kept as the record of the steps)

1. **Repo**: create `sugplu/vegas-buddy` on GitHub (public, like i5-buddy, for GitHub Pages), push `main`, turn on Pages.
2. **Worker and domain**: follow `~/Dominares/ship/vegas-buddy-worker/README.md` (D1 database, Geoapify secret,
   `wrangler deploy`, which puts vegas.dominares.org on the dominares.org zone).
3. **Check privacy.html** against the real setup, then open https://vegas.dominares.org/ on a phone and run a demo.
4. **iPhone app**: `~/Dominares/ship/vegas-buddy-ios` (README there): create the App Store Connect record for
   `org.dominares.vegasbuddy`, archive, upload, fill the listing from `store/listing.md`, add the screenshots.
   Done: the listing is 6841833735, set in `js/native.js` `STORE_ID` (web 1.0.3), which turns on the App Store badge,
   the plain App Store link, and in the iPhone app the Rate row and the update check.
5. **Launchpad**: add the rows (web app, iPhone app).
