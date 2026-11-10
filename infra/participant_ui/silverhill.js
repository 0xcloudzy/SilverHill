/* Static-page navigation only. The native scoreboard keeps FAUST's scripts. */
(function () {
  'use strict';
  const page = document.body.dataset.page;
  const id = {home: 'home-link', guide: 'guide-link'}[page];
  if (!id) return;
  const link = document.getElementById(id);
  if (link) link.setAttribute('aria-current', 'page');
})();
