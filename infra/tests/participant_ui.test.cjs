const {test} = require('node:test');
const assert = require('node:assert/strict');
const {validate, visibleTeams} = require('../participant_ui/silverhill.js');
const fs = require('node:fs');
const vm = require('node:vm');
test('landing and guide activate their nav link without any score polling', () => {
  const source=fs.readFileSync(require.resolve('../participant_ui/silverhill.js'),'utf8');
  for (const page of ['home','guide']) {
    let selected;
    const window={document:{body:{dataset:{page}},getElementById:id=>({
      setAttribute:(name,value)=>{selected={id,name,value};}
    })},fetch:()=>assert.fail('Static page requested a feed'),setInterval:()=>assert.fail('Static page started polling')};
    vm.runInNewContext(source,{window,Intl});
    assert.deepEqual(selected,{id:page+'-link',name:'aria-current',value:'page'});
  }
});
const fixture = () => ({tick:4, 'status-descriptions':{'0':'OK','1':'DOWN'}, teams:[
  {id:1,rank:2,name:'<script>alert(1)</script>',offense:3,defense:2,sla:1,total:6,services:[{status:0}]},
  {id:2,rank:1,name:'Hill Climbers',offense:7,defense:2,sla:1,total:10,services:[{status:1}]}
]});
test('uses backend ranking and preserves real score values', () => {
  const result=validate(fixture(),{services:['Example']});
  assert.deepEqual(visibleTeams(result,'').map(t=>t.id),[2,1]);
  assert.equal(visibleTeams(result,'HILL')[0].total,10);
  assert.equal(visibleTeams(result,'missing').length,0);
  assert.equal(result.scores.teams[0].name,'<script>alert(1)</script>');
});
test('rejects missing, nonfinite, duplicate and mismatched data rather than fabricating scores', () => {
  for (const mutate of [s=>delete s.tick,s=>s.teams[0].total=NaN,
    s=>s.teams[0].total='6',s=>s.teams[1].id=1,s=>s.teams[0].services=[]]) {
    const scores=fixture();mutate(scores);
    assert.throws(()=>validate(scores,{services:['Example']}));
  }
});
test('pre-game and empty competition results are accepted without invented participants', () => {
  const result=validate({tick:-1,teams:[],'status-descriptions':{}},{services:[]});
  assert.deepEqual(visibleTeams(result,''),[]);
});
