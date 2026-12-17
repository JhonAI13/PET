/*
 * storage.js - Persistencia Offline-First (localStorage + IndexedDB)
 */
(function (global) {
  const KEYS = {
    SOUL_B64: "pet_alma_soul_b64",
    DSL: "pet_regras_dsl",
    LOG_EVENTS: "pet_log_events",
    EMPTY_BODY: "pet_corpo_vazio",
    GH_CFG: "pet_gh_cfg"
  };

  function toB64(u8) {
    let bin = "";
    for (let i = 0; i < u8.length; i++) bin += String.fromCharCode(u8[i]);
    return btoa(bin);
  }

  function fromB64(b64) {
    const bin = atob(b64);
    const u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    return u8;
  }

  function saveSoulBytes(u8) {
    localStorage.setItem(KEYS.SOUL_B64, toB64(u8));
  }

  function loadSoulBytes() {
    const b64 = localStorage.getItem(KEYS.SOUL_B64);
    return b64 ? fromB64(b64) : null;
  }

  function saveDSL(text) {
    localStorage.setItem(KEYS.DSL, text);
  }

  function loadDSL(fallback) {
    return localStorage.getItem(KEYS.DSL) || fallback;
  }

  function saveLogs(arr) {
    localStorage.setItem(KEYS.LOG_EVENTS, JSON.stringify(arr.slice(-120)));
  }

  function loadLogs() {
    try {
      return JSON.parse(localStorage.getItem(KEYS.LOG_EVENTS) || "[]");
    } catch {
      return [];
    }
  }

  function setEmptyBody(flag) {
    localStorage.setItem(KEYS.EMPTY_BODY, flag ? "1" : "0");
  }

  function isEmptyBody() {
    return localStorage.getItem(KEYS.EMPTY_BODY) === "1";
  }

  function wipeLocalPet() {
    localStorage.removeItem(KEYS.SOUL_B64);
    localStorage.removeItem(KEYS.DSL);
    localStorage.removeItem(KEYS.LOG_EVENTS);
    setEmptyBody(true);
  }

  function saveGitHubCfg(cfg) {
    localStorage.setItem(KEYS.GH_CFG, JSON.stringify(cfg));
  }

  function loadGitHubCfg() {
    try {
      return JSON.parse(localStorage.getItem(KEYS.GH_CFG) || "{}");
    } catch {
      return {};
    }
  }

  global.PetStorage = {
    toB64, fromB64,
    saveSoulBytes, loadSoulBytes,
    saveDSL, loadDSL,
    saveLogs, loadLogs,
    setEmptyBody, isEmptyBody, wipeLocalPet,
    saveGitHubCfg, loadGitHubCfg
  };
})(window);
