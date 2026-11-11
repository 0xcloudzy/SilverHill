/* Remove unused navigation; the native engine still builds every score cell. */
(function () {
  'use strict';
  function clean() {
    document.querySelectorAll('.navbar, .nav-pills').forEach(node => node.remove());
    document.querySelectorAll('a[href^="/competition/status/"]').forEach(node => node.removeAttribute('href'));
  }
  function ready() {
    clean();
    const observer = new MutationObserver(() => {
      clean();
      if (document.querySelector('tr[id^="team-"]:not([hidden])')) observer.disconnect();
    });
    observer.observe(document.body, {childList: true, subtree: true});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready, {once: true});
  else ready();
})();
