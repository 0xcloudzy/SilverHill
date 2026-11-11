/* Refresh real published results; frozen results never schedule another refresh. */
(async function () {
  'use strict';
  try {
    const response = await fetch('/competition/state.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('Publication state unavailable');
    const state = await response.json();
    if (state.state !== 'frozen') window.setTimeout(() => window.location.reload(), 30000);
  } catch (_) {
    const notice = document.createElement('p');
    notice.setAttribute('role', 'alert');
    notice.textContent = 'Updates unavailable. Showing the last loaded page; please refresh.';
    document.body.prepend(notice);
  }
})();
