// Run with node test_viewer.cjs. No packages or network access required.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const read = name => fs.readFileSync(path.join(__dirname,name),'utf8');
const js = read('viewer.html').split('<script>')[1].split('</script>')[0];
new Function(js); // Parse the complete script, including UI handlers.
const {files,pairs,example,local} = new Function(
  js.split('const el=')[0]+';return {files,pairs,example,local}'
)();
assert.equal(files.length,18);
assert.equal(pairs.length,153);
for(let a=0;a<18;a++){
  assert.throws(()=>example(a,a));
  for(let b=0;b<18;b++){
    if(a===b)continue;
    const {counts,drops}=example(a,b);
    const [both,x,y,wrong]=counts;
    assert.deepEqual(example(b,a).counts,[both,y,x,wrong]);
    const same=files[a].slice(0,8)===files[b].slice(0,8);
    assert.equal(both+x+y+wrong,same?30:0);
    assert.deepEqual(drops,same?[0,0,0]:[29,2,0]);
  }
}
assert.deepEqual(example(13,17).counts,[10,5,5,10]);
assert.deepEqual(example(0,1).counts,[1,5,1,23]);
const demo=JSON.parse(read('demo-result.json'));
assert.deepEqual(local(demo).counts,[1,0,1,1]);
assert.deepEqual(local(demo).drops,[0,0,2]);
for (const value of [-1,1.2,'1',null,Infinity,42]){
  assert.throws(()=>local({...demo,paired_counts:{...demo.paired_counts,both_correct:value}}));
}
assert.throws(()=>local({...demo,excluded:{unexpected:1}}));
assert.throws(()=>local({}));
console.log('Passed 306 ordered comparisons, duplicate checks and JSON tests.');
