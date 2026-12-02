// Scavenger Hunt: a list of things to spot, picked for the stretch of I-15 you are on (the app's passport regions), plus a
// few that work anywhere. Tap to check. Finish a list for a celebration and a stamp for that stretch.
// Everything regional is backed by the app's own data: an item is only offered in a region when its `proof` matches the
// text of the landmarks (or the stretch notes) that lie there. Items with no proof are everyday sights of that stretch
// (a palm tree, a Joshua tree, a billboard for a show) or work on any road (a red truck). No brand names. Store key "hunt": {lists: {regionId: {ids, done, at}}, stamps: {regionId: ms}, sel}.

import { t } from "../i18n.js";
import * as i18n from "../i18n.js";
const N = 14;   // items on a list

/** [id, emoji, words, regions (the I-15 passport regions sd, ie, hd, mj, lv; "*" = anywhere), proof (regex on the region's text) | null, seasons | null]. null proof = an everyday sight of that area. */
export const ITEMS = [
  // San Diego County
  ["avocado", "\u{1F951}", t("games.hunt.it_avocado"), ["sd"], /avocado/i],
  ["hodges", "\u{1F309}", t("games.hunt.it_hodges"), ["sd"], /crosses Lake Hodges on a bridge/],
  ["express", "\u{1F537}", t("games.hunt.it_express"), ["sd"], null],
  ["palm", "\u{1F334}", t("games.hunt.it_palm"), ["sd", "ie", "lv"], null],
  ["stadium", "\u{1F3DF}️", t("games.hunt.it_stadium"), ["sd", "lv"], /Stadium/],
  ["small-plane", "\u{1F6E9}️", t("games.hunt.it_small_plane"), ["sd"], /small aircraft/],
  ["air-station", "\u{1F681}", t("games.hunt.it_air_station"), ["sd"], /Air Station Miramar/],
  ["boulders-sd", "⛰️", t("games.hunt.it_boulders_sd"), ["sd"], null],
  ["golf", "⛳", t("games.hunt.it_golf"), ["sd", "ie"], null],
  ["checkpoint", "\u{1F6D1}", t("games.hunt.it_checkpoint"), ["sd"], /Border Patrol checkpoint/],
  // Temecula and the Inland Empire
  ["vineyard", "\u{1F347}", t("games.hunt.it_vineyard"), ["ie"], /vineyard/i],
  ["balloon", "\u{1F388}", t("games.hunt.it_balloon"), ["ie"], null],
  ["elsinore", "\u{1F3DE}️", t("games.hunt.it_elsinore"), ["ie"], /Lake Elsinore/],
  ["warehouse", "\u{1F3ED}", t("games.hunt.it_warehouse"), ["ie"], null],
  ["snow-peaks", "\u{1F3D4}️", t("games.hunt.it_snow_peaks"), ["ie", "hd"], null, ["winter", "spring"]],
  ["train-ie", "\u{1F686}", t("games.hunt.it_train_ie"), ["ie"], null],
  ["jet-ie", "\u{1F6EC}", t("games.hunt.it_jet_ie"), ["ie"], /Ontario International Airport/],
  ["citrus", "\u{1F34A}", t("games.hunt.it_citrus"), ["ie"], /citrus/i],
  ["ramps", "\u{1F6E3}️", t("games.hunt.it_ramps"), ["ie", "lv"], null],
  ["route66", "\u{1F6E3}️", t("games.hunt.it_route66"), ["ie", "hd"], /Route 66/],
  // Cajon Pass and the High Desert
  ["train-cajon", "\u{1F682}", t("games.hunt.it_train_cajon"), ["hd"], /trains/i],
  ["runaway", "\u{1F6A7}", t("games.hunt.it_runaway"), ["hd", "mj"], null],
  ["joshua", "\u{1F335}", t("games.hunt.it_joshua"), ["hd", "mj"], null],
  ["wind-sign", "\u{1F4A8}", t("games.hunt.it_wind_sign"), ["hd", "mj"], /wind/i],
  ["slanted-rocks", "⛰️", t("games.hunt.it_slanted_rocks"), ["hd"], /Mormon Rocks/],
  ["summit-sign", "\u{1F4C8}", t("games.hunt.it_summit_sign"), ["hd", "mj"], /Summit/],
  ["brake-check", "\u{1F6D1}", t("games.hunt.it_brake_check"), ["hd", "mj"], null],
  ["slow-rig", "\u{1F69B}", t("games.hunt.it_slow_rig"), ["hd", "mj"], null],
  ["riverbed", "\u{1F3DC}️", t("games.hunt.it_riverbed"), ["hd", "mj"], /Mojave River/],
  ["tumbleweed", "\u{1F33F}", t("games.hunt.it_tumbleweed"), ["hd", "mj"], null],
  ["power-lines", "⚡", t("games.hunt.it_power_lines"), ["hd", "mj"], null],
  // the Mojave
  ["dry-lake", "\u{1F3DC}️", t("games.hunt.it_dry_lake"), ["mj", "lv"], /dry lake/i],
  ["zzyzx", "\u{1F520}", t("games.hunt.it_zzyzx"), ["mj"], /Zzyzx/],
  ["thermometer", "\u{1F321}️", t("games.hunt.it_thermometer"), ["mj"], /Thermometer/],
  ["services", "⛽", t("games.hunt.it_services"), ["mj"], null],
  ["solar", "☀️", t("games.hunt.it_solar"), ["mj"], /solar towers/i],
  ["dust-devil", "\u{1F32A}️", t("games.hunt.it_dust_devil"), ["hd", "mj"], null],
  ["ghost-town", "\u{1F3DA}️", t("games.hunt.it_ghost_town"), ["mj"], /Ghost Town/],
  ["mine", "⛏️", t("games.hunt.it_mine"), ["mj"], /rare earth mine/i],
  ["mirage", "\u{1F30A}", t("games.hunt.it_mirage"), ["mj"], null, ["spring", "summer", "fall"]],
  ["train-mj", "\u{1F682}", t("games.hunt.it_train_mj"), ["mj"], null],
  ["truck-stop", "\u{1F69A}", t("games.hunt.it_truck_stop"), ["hd", "mj"], null],
  // Primm to Las Vegas
  ["skyline", "\u{1F3D9}️", t("games.hunt.it_skyline"), ["lv"], /Strip/],
  ["coaster", "\u{1F3A2}", t("games.hunt.it_coaster"), ["lv"], /roller coaster/i],
  ["billboard", "\u{1F3A4}", t("games.hunt.it_billboard"), ["lv"], null],
  ["limo", "\u{1F698}", t("games.hunt.it_limo"), ["lv"], null],
  ["jet-lv", "\u{1F6EC}", t("games.hunt.it_jet_lv"), ["lv"], /airport/i],
  ["painted-rocks", "\u{1F3A8}", t("games.hunt.it_painted_rocks"), ["lv"], /Seven Magic Mountains/],
  ["casino", "\u{1F3B0}", t("games.hunt.it_casino"), ["lv"], /casino/i],
  ["giant-hotel", "\u{1F3E8}", t("games.hunt.it_giant_hotel"), ["lv"], null],
  ["pyramid", "\u{1F53A}", t("games.hunt.it_pyramid"), ["lv"], /pyramid/i],
  ["tall-tower", "\u{1F5FC}", t("games.hunt.it_tall_tower"), ["lv"], /tower is 1,1/],
  ["neon", "✨", t("games.hunt.it_neon"), ["lv"], null],
  ["helicopter", "\u{1F681}", t("games.hunt.it_helicopter"), ["lv"], null],
  // anywhere
  ["red-truck", "\u{1F69A}", t("games.hunt.a_red_truck"), ["*"], null],
  ["rv", "\u{1F690}", t("games.hunt.an_rv_or_a_camper_van"), ["*"], null],
  ["dog", "\u{1F415}", t("games.hunt.a_dog_in_a_car_window"), ["*"], null],
  ["plate", "\u{1F698}", t("games.hunt.a_license_plate_from_another_state"), ["*"], null],
  ["bigrig", "\u{1F69B}", t("games.hunt.a_big_rig_with_two_trailers"), ["*"], null],
  ["motorcycle", "\u{1F3CD}️", t("games.hunt.a_motorcycle"), ["*"], null],
  ["school-bus", "\u{1F68C}", t("games.hunt.a_school_bus"), ["*"], null],
  ["bikes", "\u{1F6B2}", t("games.hunt.bikes_on_a_car"), ["*"], null],
  ["boat", "\u{1F6A4}", t("games.hunt.a_boat_on_a_trailer"), ["*"], null],
  ["patrol", "\u{1F693}", t("games.hunt.a_highway_patrol_car"), ["*"], null],
  ["horse", "\u{1F434}", t("games.hunt.a_horse_trailer_or_a_horse_in_a_field"), ["*"], null],
  ["rest", "\u{1F6BB}", t("games.hunt.a_rest_area_sign"), ["*"], null],
];
const BY_ID = new Map(ITEMS.map(it => [it[0], it]));
const REGION_SEASON = d => { try { return d.seasonOf ? d.seasonOf(new Date()) : null; } catch { return null; } };

export function create(ctx) {
  const { h, icon, safe, shuffle, fmtDate } = ctx;
  const host = ctx.pane;
  const D = () => ctx.D();
  const regions = () => (Array.isArray(D().REGIONS) ? D().REGIONS : []).filter(r => r && r.id && isFinite(r.from) && isFinite(r.to));
  const rec0 = () => { const r = ctx.store("hunt", null); return r && typeof r === "object" ? r : {}; };
  let st = loadState();
  let sel = null;   // the region id on screen
  const live = h("p", { class: "pl-sr", role: "status" });
  let confirmEl = null;

  function loadState() {
    const r = rec0(), lists = {}, stamps = {};
    for (const [rid, l] of Object.entries(r.lists && typeof r.lists === "object" ? r.lists : {})) {
      if (!l || !Array.isArray(l.ids)) continue;
      const ids = l.ids.filter(id => BY_ID.has(id));
      if (ids.length < 3) continue;
      lists[rid] = { ids, done: (Array.isArray(l.done) ? l.done : []).filter(id => ids.includes(id)), at: ctx.num(l.at) };
    }
    for (const [rid, t] of Object.entries(r.stamps && typeof r.stamps === "object" ? r.stamps : {})) if (typeof t === "number" && isFinite(t)) stamps[rid] = t;
    return { lists, stamps, sel: typeof r.sel === "string" ? r.sel : null };
  }
  const saveState = () => ctx.save("hunt", st);

  /* ---------- what the data says about a stretch of road ---------- */
  const textCache = new Map();
  function regionText(r) {
    if (textCache.has(r.id)) return textCache.get(r.id);
    const P = (Array.isArray(D().PLACES) ? D().PLACES : []).filter(p => p && p.m >= r.from && p.m < r.to);
    const Z = (Array.isArray(D().ZONES) ? D().ZONES : []).filter(z => z && z.to > r.from && z.from < r.to);
    const t = P.map(p => `${p.name}. ${p.text || ""} ${p.more || ""}`).join("\n") + "\n" + Z.map(z => `${z.label}. ${z.text || ""} ${Object.values(z.seasons || {}).join(" ")}`).join("\n");
    textCache.set(r.id, { t, P });
    return textCache.get(r.id);
  }
  /** The items this region can offer today, each backed by the data (or a bingo classic for the area). */
  function eligible(r) {
    const { t } = regionText(r);
    const season = REGION_SEASON(D());
    return ITEMS.filter(it => {
      const [, , , regs, proof, seasons] = it;
      if (!regs.includes(r.id)) return false;
      if (seasons && season && !seasons.includes(season)) return false;
      if (proof instanceof RegExp) return proof.test(t);
      return true;
    });
  }
  const universal = () => ITEMS.filter(it => it[3].includes("*"));

  function deal(r) {
    const reg = shuffle(eligible(r).filter(it => !it[3].includes("*")));
    const uni = shuffle(universal());
    const nUni = Math.max(4, N - Math.min(reg.length, N - 4));
    const picks = shuffle([...reg.slice(0, N - nUni), ...uni.slice(0, nUni)]).slice(0, N);
    return { ids: picks.map(it => it[0]), done: [], at: Date.now() };
  }
  function listFor(r) {
    let l = st.lists[r.id];
    if (!l) { l = st.lists[r.id] = deal(r); saveState(); }
    return l;
  }
  const here = () => { if (!ctx.hasPos()) return null; try { return D().regionAt?.(ctx.S().m) || null; } catch { return null; } };
  const regionById = id => regions().find(r => r.id === id) || null;
  function pickRegion() {
    const hr = here();
    return (hr && regionById(hr.id)) || regionById(st.sel) || regions()[0] || null;
  }

  /* ---------- play ---------- */
  function toggle(id) {
    const r = regionById(sel);
    if (!r) return false;
    const l = listFor(r);
    if (!l.ids.includes(id)) return false;
    const was = l.done.includes(id);
    l.done = was ? l.done.filter(x => x !== id) : [...l.done, id];
    saveState();
    const complete = !was && l.done.length === l.ids.length;
    if (!was) { ctx.chime(complete ? "success" : "soft"); ctx.buzz(20); }
    render(id);
    const it = BY_ID.get(id);
    ctx.announce(t("games.hunt.x1_x2_length_of_length2", { x1: it[2], x2: was ? t("games.hunt.unchecked") : t("games.hunt.checked"), length: l.done.length, length2: l.ids.length }));
    if (complete) finishList(r);
    return !was;
  }
  function finishList(r) {
    const first = !st.stamps[r.id];
    st.stamps[r.id] = Date.now();
    saveState();
    render();
    if (first) ctx.cheer({ top: t("games.hunt.scavenger_hunt"), title: t("games.hunt.all_found"), sub: t("games.hunt.a_stamp_for_name", { name: r.name }), speak: [ctx.LINES.hunt.done, "play:hunt:done"] });
    else ctx.toast(t("games.hunt.you_found_everything_on_this_list", { name: r.name }));
  }
  function newList() {
    const r = regionById(sel);
    if (!r) return;
    st.lists[r.id] = deal(r);
    saveState();
    if (confirmEl) confirmEl.hidden = true;
    render();
    ctx.announce(t("games.hunt.here_is_a_fresh_list"));
  }
  function select(id) { if (regionById(id)) { sel = id; st.sel = id; saveState(); render(); } }

  /* ---------- drawing ---------- */
  function stampEl(r, t) {
    return h("li", { class: "pl-stamp" + (t ? " on" : ""), "aria-label": `${r.name}: ${t ? i18n.t("games.hunt.stamped_t", { t: fmtDate(t) }) : i18n.t("games.hunt.no_stamp_yet")}` },
      h("span", { class: "pl-stamp-ring", "aria-hidden": "true" }, t ? icon("check", "pl-ic") : null),
      h("span", { class: "pl-stamp-t", "aria-hidden": "true" }, r.name.split(" & ")[0].split(" and ")[0]));
  }
  function render(freshId) {
    host.textContent = "";
    const R = regions();
    if (!R.length) {
      host.append(h("div", { class: "pl-q pl-empty" }, h("p", { class: "pl-qt" }, t("games.hunt.this_game_needs_the_roads_regions")), h("p", { class: "pl-why" }, t("games.hunt.they_come_with_the_apps_road_data"))));
      return;
    }
    if (!sel || !regionById(sel)) sel = pickRegion().id;
    const r = regionById(sel);
    const l = listFor(r);
    const hr = here();
    // which stretch
    host.append(h("div", { class: "pl-hregions", role: "group", "aria-label": t("games.hunt.stretch_of_road") },
      R.map(x => h("button", { class: "pl-hreg" + (st.stamps[x.id] ? " stamped" : ""), type: "button", "data-r": x.id, "aria-pressed": String(x.id === sel),
        "aria-label": `${x.name}${st.stamps[x.id] ? t("games.hunt.stamped") : ""}${hr && hr.id === x.id ? t("games.hunt.you_are_here") : ""}`, onclick: safe(() => select(x.id), "region") },
        h("span", { "aria-hidden": "true" }, shortRegion(x.name)), hr && hr.id === x.id ? h("i", { class: "pl-hreg-here", "aria-hidden": "true" }) : null, st.stamps[x.id] ? icon("check", "pl-ic pl-hreg-ck") : null))));
    if (hr && hr.id !== sel && regionById(hr.id)) {
      host.append(h("div", { class: "pl-banner" }, h("span", null, t("games.hunt.you_are_in_name_now", { name: hr.name })),
        h("button", { class: "link", type: "button", "data-k": "switch", onclick: safe(() => select(hr.id), "switch") }, t("games.hunt.switch_to_its_list"))));
    }
    const done = l.done.length, total = l.ids.length;
    host.append(h("div", { class: "pl-pl-stats pl-hunt-head" },
      h("div", { class: "pl-pl-big" }, h("b", { class: "pl-pl-n" }, t("games.hunt.done_of_total", { done, total })), h("span", null, t("games.hunt.spotted"))),
      h("div", { class: "pl-pl-bar", role: "img", "aria-label": t("games.hunt.done_of_total_spotted", { done, total }) }, h("i", { style: `width:${Math.round(done / total * 100)}%` })),
      h("p", { class: "pl-pl-sub" }, t("games.hunt.look_for_these_in_name", { name: r.name }), st.stamps[r.id] ? t("games.hunt.stamped_x1", { x1: fmtDate(st.stamps[r.id]) }) : "")));
    const ul = h("ul", { class: "pl-hlist" });
    for (const id of l.ids) {
      const it = BY_ID.get(id), on = l.done.includes(id);
      ul.append(h("li", null, h("button", { class: "pl-hitem" + (on ? " on" : "") + (id === freshId ? " fresh" : ""), type: "button", "data-id": id, "aria-pressed": String(on),
        onclick: safe(() => toggle(id), "item " + id) },
        h("span", { class: "pl-hitem-e", "aria-hidden": "true" }, it[1]),
        h("span", { class: "pl-hitem-t" }, it[2]),
        h("span", { class: "pl-hitem-c", "aria-hidden": "true" }, on ? icon("check", "pl-ic") : null))));
    }
    host.append(ul);
    confirmEl = h("div", { class: "pl-confirm", hidden: true, role: "group", "aria-label": t("games.hunt.start_a_fresh_list") },
      h("p", null, t("games.hunt.deal_a_new_list_for_this_stretch_the")),
      h("div", { class: "pl-row" },
        h("button", { class: "secondary", type: "button", "data-k": "keep", onclick: () => { confirmEl.hidden = true; host.querySelector('[data-k="new"]').focus({ preventScroll: true }); } }, t("games.hunt.keep_this_list")),
        h("button", { class: "primary", type: "button", "data-k": "new-yes", onclick: safe(newList, "new list") }, t("games.hunt.new_list"))));
    host.append(h("div", { class: "pl-row pl-hfoot" },
      h("button", { class: "secondary pl-new", type: "button", "data-k": "new", onclick: safe(() => { if (!l.done.length) return newList(); confirmEl.hidden = false; confirmEl.querySelector("button.secondary").focus({ preventScroll: true }); try { confirmEl.scrollIntoView({ block: "nearest" }); } catch { /* old browsers */ } }, "ask new list") }, icon("shuffle"), t("games.hunt.new_list")),
      h("p", { class: "pl-how" }, t("games.hunt.tap_an_item_when_someone_in_the_car"))), confirmEl);
    host.append(h("h3", { class: "sub" }, t("games.hunt.stamp_book_length_of_length2", { length: Object.keys(st.stamps).filter(k => regionById(k)).length, length2: R.length })), h("ul", { class: "pl-stamps" }, R.map(x => stampEl(x, st.stamps[x.id]))), live);
  }
  const shortRegion = n => n.split(" & ")[0].split(" and ")[0].replace(/^The /, "").replace(/ (Country|County)$/, "").trim();

  render();
  return {
    show() { const hr = here(); if (hr && !sel) sel = hr.id; render(); },
    hide() {},
    toggle, select, newList,
    eligible: rid => { const r = regionById(rid); return r ? eligible(r).map(it => it[0]) : []; },
    state: () => { const r = regionById(sel); const l = r && st.lists[r.id]; return { region: sel, ids: l ? l.ids.slice() : [], done: l ? l.done.slice() : [], stamps: { ...st.stamps }, total: l ? l.ids.length : 0 }; },
  };
}
