// The synthetic voice-command bank (tools/fixtures/listen-bank.json): about 1,800 things people say in the car, each
// with the command the app should run. Pure: tools/test-listen.html runs it in the browser, tools/listen_bank.mjs in
// node (quick runs while tuning listen.js rules). Nothing here is heard.
//
// Rows: {t: text, cmd, arg, g: group, s: style}. The rows are the road-neutral part of I-5 Buddy's bank (see the file's
// "about"): none names a place, except a few "how far to San Diego". Every row runs with a typical moment of a drive:
// near mile 250 in the Mojave (just past Baker), heading north, with the landmarks in sight as the places near us.

const norm = s => String(s == null ? "" : s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();

/** The context every row runs in. */
export function bankContext(L, data, m = 250, dir = "N") {
  const places = (data.places || []).map(p => p.name);
  const dests = (data.dests || []).map(d => d.name);
  const ahead = x => (dir === "S" ? m - x : x - m);
  const near = (data.places || []).filter(p => ahead(p.m) > -3 && ahead(p.m) < 15).map(p => ({ name: p.name, side: "", d: ahead(p.m) }));
  return { places, dests, dir, near };
}

/** Did the parser do what the row expects? */
export function rowPass(row, got) {
  if (got.cmd !== row.cmd) return false;
  const want = row.arg;
  if (want == null || want === "") return true; // the label names no argument: any is fine
  if (typeof want === "boolean" || typeof got.arg === "boolean") return String(got.arg) === String(want);
  if (row.cmd === "howfar") return norm(got.arg) === norm(want) || norm(got.past) === norm(want);
  if (row.cmd === "distance" || row.cmd === "more") return [got.arg, ...(got.cands || [])].some(x => norm(x) === norm(want));
  if (row.cmd === "answer") return String(got.arg) === String(want);
  return norm(got.arg) === norm(want);
}

/** Run the bank: totals, by group and by command, and every failure. */
export function runBank(rows, L, ctx) {
  const res = { total: 0, pass: 0, byGroup: {}, byCmd: {}, fails: [] };
  for (const row of rows) {
    const got = L.chooseCommand([row.t], ctx.dests, { places: ctx.places, dir: ctx.dir, near: ctx.near });
    const ok = rowPass(row, got);
    res.total++; if (ok) res.pass++;
    const g = res.byGroup[row.g] || (res.byGroup[row.g] = [0, 0]); g[1]++; if (ok) g[0]++;
    const c = res.byCmd[row.cmd] || (res.byCmd[row.cmd] = [0, 0]); c[1]++; if (ok) c[0]++;
    if (!ok) res.fails.push({ t: row.t, g: row.g, cmd: row.cmd, arg: row.arg, got: got.cmd, gotArg: got.arg === undefined ? null : got.arg, gotQ: got.q || null });
  }
  return res;
}
