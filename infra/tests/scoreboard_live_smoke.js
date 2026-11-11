/* Exercise page refresh against advancing, unchanged and unavailable rounds. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const code = fs.readFileSync(path.join(__dirname, '../participant_ui/scoreboard-live.js'), 'utf8');

async function fixture(tick, response) {
  const timers = [], nodes = new Map();
  let reloads = 0;
  nodes.set('tick', {textContent: String(tick)});
  const context = {
    window: {setTimeout: (fn, delay) => { assert.equal(delay, 15000); timers.push(fn); },
             location: {reload: () => reloads++}},
    fetch: async (url, options) => {
      assert.equal(url, '/competition/scoreboard.json');
      assert.equal(options.cache, 'no-store');
      return response();
    },
    document: {
      getElementById: id => nodes.get(id),
      createElement: () => ({setAttribute() {}, remove() {nodes.delete(this.id);}}),
      body: {prepend: node => nodes.set(node.id, node)}
    }
  };
  vm.runInNewContext(code, context);
  await timers.shift()();
  return {timers, nodes, reloads: () => reloads};
}

(async () => {
  const advancing = await fixture(4, () => ({ok: true, json: async () => ({tick: 5})}));
  assert.equal(advancing.reloads(), 1); assert.equal(advancing.timers.length, 0);
  const unchanged = await fixture(5, () => ({ok: true, json: async () => ({tick: 5})}));
  assert.equal(unchanged.reloads(), 0); assert.equal(unchanged.timers.length, 1);
  let unavailable = true;
  const recovery = await fixture(5, () => unavailable ? {ok: false} : {ok: true, json: async () => ({tick: 5})});
  assert.ok(recovery.nodes.has('scoreboard-update-warning'));
  assert.equal(recovery.reloads(), 0);
  unavailable = false; await recovery.timers.shift()();
  assert.equal(recovery.nodes.has('scoreboard-update-warning'), false);
  console.log('Passed: newer round refresh, unchanged round, outage notice and recovery.');
})().catch(error => { console.error(error); process.exitCode = 1; });
