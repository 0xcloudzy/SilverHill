/* Reload the native table only after the engine publishes a newer round. */
(function () {
  'use strict';
  async function check() {
    try {
      const response = await fetch('/competition/scoreboard.json', {cache: 'no-store'});
      if (!response.ok) throw new Error('Score source unavailable');
      const board = await response.json();
      const node = document.getElementById('tick');
      const text = node ? node.textContent.trim() : '';
      const shown = /^-?\d+$/.test(text) ? Number(text) : null;
      if (shown !== null && Number.isInteger(board.tick) && board.tick > shown) {
        window.location.reload();
        return;
      }
      document.getElementById('scoreboard-update-warning')?.remove();
    } catch (_) {
      if (!document.getElementById('scoreboard-update-warning')) {
        const notice = document.createElement('p');
        notice.id = 'scoreboard-update-warning';
        notice.setAttribute('role', 'alert');
        notice.textContent = 'Score updates unavailable. Showing the last loaded round; retrying.';
        document.body.prepend(notice);
      }
    }
    window.setTimeout(check, 15000);
  }
  window.setTimeout(check, 15000);
})();
