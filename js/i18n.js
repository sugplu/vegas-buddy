// Vegas Buddy's words.
//
// Every word the app shows or says comes from t("key") (or t("key", {name: value}) for a sentence with blanks), with
// its English in i18n/en.json. index.html marks its words with data-i18n="key" (text), data-i18n-html="key" (markup)
// and data-i18n-attr="aria-label:key;title:key" (attributes), so a second language can be laid over the page later.
//
// Vegas Buddy 1.0 is English only. The engine it was forked from (I-5 Buddy 3.1.7) also ran in Spanish; this module
// keeps that engine's exports (LANG, IS_ES, loc, applyDom, localizeData ...) so the rest of the code is unchanged, but
// the language is always "en": there is no second dictionary, no Spanish road data and no language setting. To add a
// language again, bring back I-5 Buddy's js/i18n.js and build the second dictionary and data overlay.
const BASE = (() => { try { return new URL("../", import.meta.url); } catch { return null; } })();

async function loadJSON(path) {
  if (!BASE) return {};
  const ac = typeof AbortController === "function" ? new AbortController() : null;
  const timer = setTimeout(() => { try { ac && ac.abort(); } catch {} }, 15000);
  try {
    const r = await fetch(new URL(path, BASE).href, ac ? { signal: ac.signal } : undefined);
    const j = r.ok ? await r.json() : {};
    return j && typeof j === "object" && !Array.isArray(j) ? j : {};
  } catch { return {}; } finally { clearTimeout(timer); }
}

export const LANGS = ["en"];
// the dictionary is in sw.js SHELL, so an installed app reads it from its own copy
const EN = await loadJSON("i18n/en.json");
/** The language of this page load: always "en" in this build. */
export const LANG = "en";
export const IS_ES = false;
try { document.documentElement.lang = LANG; } catch {}

/** The words for key, with {name} blanks filled from vars. A key the dictionary does not have shows itself
    (tools/test-i18n.html?s=keys catches it). */
export function t(key, vars) {
  let s = EN[key];
  if (typeof s !== "string") s = String(key);
  if (vars) s = s.replace(/\{(\w+)\}/g, (m, k) => (Object.prototype.hasOwnProperty.call(vars, k) ? String(vars[k]) : m));
  return s;
}
/** The English words for key (the same as t in this build). */
export const en = t;
/** True when this language has its own words for key (English always does). */
export const has = () => true;
/** The locale argument for Intl: what the call asks for. */
export const loc = orig => orig;
/** The Intl locale list for this language (the browser's own). */
export const LOCALE = undefined;
/** Capitalise the first letter. */
export const cap = s => (s ? String(s).charAt(0).toLocaleUpperCase() + String(s).slice(1) : "");
/** There is one language: nothing to switch. */
export function setLang() { return false; }
/** index.html is written in English: nothing to swap. */
export function applyDom() {}
/** No second language to lay over the road data. */
export function localizeData() { return { places: 0, zones: 0, trivia: 0, missions: 0, dests: 0 }; }
export const hasSpanishData = () => false;

export const i18n = { LANG, LANGS, IS_ES, t, en, has, loc, cap, setLang, applyDom, localizeData };
