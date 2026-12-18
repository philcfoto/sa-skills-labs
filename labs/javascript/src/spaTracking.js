/**
 * Lab J5: virtual page views for single-page apps (React/Next.js/Vue).
 * SPAs change the URL with history.pushState, so no page load fires and analytics
 * under-counts page views. This patches pushState/replaceState and listens for
 * popstate, then pushes a `page_view` to the data layer (deduped and debounced).
 *
 * In GTM you'd normally use the "History Change" trigger; this shows what it does.
 */
export function installSpaTracking(win = globalThis.window, { debounceMs = 50 } = {}) {
  const dl = (win.dataLayer = win.dataLayer || []);
  let lastPath = win.location.pathname + win.location.search;
  let timer;

  const track = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const path = win.location.pathname + win.location.search;
      if (path === lastPath) return;            // ignore hash-only or repeat calls
      dl.push({
        event: 'page_view',
        page_location: win.location.href,
        page_path: path,
        page_referrer: win.location.origin + lastPath,
        page_title: win.document?.title,
      });
      lastPath = path;
    }, debounceMs);
  };

  for (const fn of ['pushState', 'replaceState']) {
    const original = win.history[fn].bind(win.history);
    win.history[fn] = (...args) => {
      const out = original(...args);
      track();
      return out;
    };
  }
  win.addEventListener('popstate', track);
  return dl;
}
