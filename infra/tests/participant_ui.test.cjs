const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source=fs.readFileSync(require.resolve('../participant_ui/silverhill.js'),'utf8');
test('Home and Guide activate their own navigation without requesting engine data', () => {
  for (const page of ['home','guide']) {
    let selected;
    const document={body:{dataset:{page}},getElementById:id=>({
      setAttribute:(name,value)=>{selected={id,name,value};}
    })};
    vm.runInNewContext(source,{document,fetch:()=>assert.fail('Static page requested a feed')});
    assert.deepEqual(selected,{id:page+'-link',name:'aria-current',value:'page'});
  }
});
test('the shared script leaves the native scoreboard DOM entirely alone', () => {
  const document={body:{dataset:{}},getElementById:()=>assert.fail('Native page was modified')};
  vm.runInNewContext(source,{document,fetch:()=>assert.fail('Native feed was replaced')});
});
