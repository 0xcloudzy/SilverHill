/* Read-only FAUST score feed. No mock scores, credentials, external assets or analytics. */
(function (root) {
  'use strict';
  function validate(scores, status) {
    if (!scores || !Number.isInteger(scores.tick) || !Array.isArray(scores.teams) ||
        !status || !Array.isArray(status.services) || !status.services.every(s => typeof s === 'string') ||
        !scores['status-descriptions'] || typeof scores['status-descriptions'] !== 'object') {
      throw new Error('The score feed has an unexpected format.');
    }
    const ids = new Set();
    for (const team of scores.teams) {
      if (!team || typeof team.name !== 'string' || !Number.isInteger(team.id) || ids.has(team.id) ||
          !Number.isInteger(team.rank) || team.rank < 1 || !Array.isArray(team.services) ||
          team.services.length !== status.services.length ||
          !['offense','defense','sla','total'].every(k => typeof team[k] === 'number' && Number.isFinite(team[k])) ||
          !team.services.every(s => s && (s.status === '' || Number.isInteger(s.status)))) {
        throw new Error('The score feed contains an incomplete team result.');
      }
      ids.add(team.id);
    }
    return {scores, services: status.services};
  }
  function visibleTeams(data, query) {
    return data.scores.teams.filter(t => t.name.toLocaleLowerCase().includes(query.toLocaleLowerCase()))
      .slice().sort((a,b) => a.rank-b.rank || a.id-b.id);
  }
  const api = {validate, visibleTeams};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (!root.document) return;
  const $ = id => root.document.getElementById(id);
  const page = root.document.body.dataset.page;
  const activeLink = $(({home:'home-link', board:'board-link', guide:'guide-link'})[page]);
  if (activeLink) activeLink.setAttribute('aria-current','page');
  // Landing and guide pages stay useful when the score feed is unavailable.
  if (page !== 'board') return;
  const number = new Intl.NumberFormat('en', {maximumFractionDigits:2});
  let data = null, busy = false, lastSuccess = null;
  function cell(row, text, className) {
    const el = root.document.createElement('td'); el.textContent = text;
    if (className) el.className = className; row.append(el); return el;
  }
  function render() {
    if (!data) return;
    $('round').textContent = data.scores.tick < 0 ? 'Not yet' : String(data.scores.tick);
    $('teams').textContent = number.format(data.scores.teams.length);
    $('services').textContent = String(data.services.length);
    const fragment = root.document.createDocumentFragment();
    const teams = visibleTeams(data, $('team-search').value);
    for (const team of teams) {
      const row = root.document.createElement('tr'); if (team.rank <= 3) row.className = 'leading';
      cell(row, String(team.rank).padStart(2,'0'), 'rank'); cell(row, team.name);
      for (const k of ['offense','defense','sla','total']) cell(row, number.format(team[k]));
      const services = cell(row, '');
      team.services.forEach((s,i) => {
        const badge = root.document.createElement('span');
        const pending = s.status === '' || s.status === -1;
        const description = pending ? 'not checked' : data.scores['status-descriptions'][s.status];
        badge.className = 'badge' + (pending ? '' : s.status === 0 ? ' good' : ' bad');
        badge.textContent = data.services[i]+': '+(description || 'unknown status '+s.status);
        badge.title = 'Result for completed round '+data.scores.tick; services.append(badge);
      }); fragment.append(row);
    }
    if (!teams.length) {
      const row = root.document.createElement('tr');
      const empty = cell(row, data.scores.teams.length ? 'No teams match your search.' : 'No scored teams yet. Waiting for completed rounds.', 'empty');
      empty.colSpan = 7; fragment.append(row);
    }
    $('standings-body').replaceChildren(fragment);
  }
  async function get(path, signal) {
    const response = await root.fetch(path, {signal, cache:'no-store', credentials:'omit', redirect:'error'});
    if (!response.ok) throw new Error('Score feed returned HTTP '+response.status+'.');
    const text = await response.text();
    if (text.length > 2*1024*1024) throw new Error('Score feed exceeded the page size limit.');
    return JSON.parse(text);
  }
  async function refresh() {
    if (busy) return; busy=true; $('refresh').disabled=true;
    const controller = new AbortController(); const timer = root.setTimeout(() => controller.abort(), 5000);
    try {
      const [scores,status] = await Promise.all([
        get('/competition/scoreboard.json',controller.signal), get('/competition/status.json',controller.signal)]);
      data=validate(scores,status); lastSuccess=new Date(); render();
      $('feed-label').textContent='Connected'; $('notice').className='notice';
      $('notice').textContent=scores.tick < 0 ? 'Waiting for the first completed scoring round.' : 'Showing results from completed round '+scores.tick+'.';
      $('updated').textContent='Updated '+lastSuccess.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'});
    } catch (error) {
      controller.abort(); $('feed-label').textContent=lastSuccess ? 'Update delayed' : 'Unavailable';
      $('notice').className='notice error';
      $('notice').textContent=(error.name === 'AbortError' ? 'The score feed timed out.' : error.message)+
        (lastSuccess ? ' Showing previously loaded results; the next refresh will retry.' : ' No scores have been loaded. Please retry.');
    } finally { root.clearTimeout(timer); busy=false; $('refresh').disabled=false; }
  }
  $('team-search').addEventListener('input',render); $('refresh').addEventListener('click',refresh);
  root.document.addEventListener('visibilitychange',() => {if (!root.document.hidden) refresh();});
  root.setInterval(() => {if (!root.document.hidden) refresh();},15000); refresh();
})(typeof window === 'undefined' ? globalThis : window);
