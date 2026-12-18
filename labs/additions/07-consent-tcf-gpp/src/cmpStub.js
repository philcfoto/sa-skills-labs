// A minimal __tcfapi implementation: the API every TCF CMP exposes on window.
// Vendors call __tcfapi('addEventListener', 2, cb) and wait for tcloaded / useractioncomplete.
import { decodeTCString } from "./tcString.js";

export function installTcfApi(win, { cmpId = 999, gdprApplies = true } = {}) {
  let tcString = null;
  let status = "loading";
  let eventStatus = "cmpuishown";
  const listeners = new Map();
  let nextId = 1;

  const tcData = () => {
    const tc = tcString ? decodeTCString(tcString) : null;
    const asMap = (ids, n) => Object.fromEntries(Array.from({ length: n }, (_, i) => [i + 1, ids.includes(i + 1)]));
    return {
      tcString,
      gdprApplies,
      cmpId,
      cmpStatus: status,
      eventStatus,
      tcfPolicyVersion: tc?.policyVersion ?? 5,
      purpose: tc ? { consents: asMap(tc.purposeConsents, 11), legitimateInterests: asMap(tc.purposeLegitimateInterests, 11) } : { consents: {}, legitimateInterests: {} },
      vendor: tc ? { consents: Object.fromEntries(tc.vendorConsents.map((v) => [v, true])), legitimateInterests: {} } : { consents: {}, legitimateInterests: {} },
    };
  };

  // Replay any calls queued by the inline stub before the CMP loaded.
  const queued = Array.isArray(win.__tcfapiQueue) ? win.__tcfapiQueue : [];

  win.__tcfapi = (command, version, callback, param) => {
    if (version !== 2) return callback(null, false);
    switch (command) {
      case "ping":
        return callback({ gdprApplies, cmpLoaded: status === "loaded", cmpStatus: status, apiVersion: "2.2", cmpId }, true);
      case "getTCData":
        return callback({ ...tcData(), listenerId: undefined }, true);
      case "addEventListener": {
        const id = nextId++;
        listeners.set(id, callback);
        return callback({ ...tcData(), listenerId: id }, true);
      }
      case "removeEventListener":
        return callback(listeners.delete(param), true);
      default:
        return callback(null, false);
    }
  };

  for (const args of queued) win.__tcfapi(...args);

  return {
    /** Called by the CMP UI when the user saves choices. */
    setConsent(newTcString) {
      tcString = newTcString;
      status = "loaded";
      eventStatus = "useractioncomplete";
      for (const [id, cb] of listeners) cb({ ...tcData(), listenerId: id }, true);
    },
    /** Returning visitor: string restored from storage, no UI shown. */
    restore(storedTcString) {
      tcString = storedTcString;
      status = "loaded";
      eventStatus = "tcloaded";
      for (const [id, cb] of listeners) cb({ ...tcData(), listenerId: id }, true);
    },
  };
}
