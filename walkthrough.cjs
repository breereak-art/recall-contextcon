const assert=require('node:assert/strict'), vm=require('node:vm'),fs=require('node:fs')
async function check(){
 const url='http://127.0.0.1:8765'
 const html=await(await fetch(url)).text()
 assert.equal(html,fs.readFileSync('RECALL.html','utf8'))
 const records=Array.from(html.matchAll(/data-id="([^"]+)" data-state="([^"]+)"/g),m=>({dataset:{id:m[1],state:m[2]},querySelector:()=>({focus(){}}),scrollIntoView(){}}))
 const scenes=Array.from(html.matchAll(/class="scene"/g),()=>({}))
 const links=Array.from(html.matchAll(/data-open="([^"]+)"/g),m=>({dataset:{open:m[1]}}))
 const controls={}
 const get=id=>controls[id]??={value:''}
 const document={getElementById:get,querySelectorAll:q=>({'.record':records,'.scene':scenes,'[data-open]':links})[q]}
 vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document,location:{host:'127.0.0.1:8765'}})
 assert.equal(scenes.length,9)
 assert.equal(records.length,30)
 assert.equal(links.length,3)
 for(let i=0;i<9;i++){
  assert.equal(scenes.filter(s=>!s.hidden).length,1)
  assert.equal(scenes[i].hidden,false)
  get('next').onclick()
 }
 assert.equal(scenes[0].hidden,false)
 get('next').onclick();get('back').onclick()
 assert.equal(scenes[0].hidden,false)
 for(const [v,n] of [['BLOCKED',6],['REVIEW',6],['CLOSED',6],['COMMITTED',12]]){
  get('filter').value=v;get('filter').onchange()
  assert.equal(records.filter(r=>!r.hidden).length,n)
 }
 get('query').value='b1';get('query').oninput()
 assert.equal(records.filter(r=>!r.hidden).length,0)
 for(const link of links){
  link.onclick({preventDefault(){}})
  assert.deepEqual(records.filter(x=>x.open&&!x.hidden).map(x=>x.dataset.id),[link.dataset.open])
 }
 assert.equal((await fetch(url+'/live-proof/ledger.db')).status,404)
 console.log('PASS / recorded page, 9-step replay, restart, back, 30 records, filters, empty state, A1/B1/C1 drilldowns, no database route')
}
check()
