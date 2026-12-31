const url='http://127.0.0.1:8765'
const assert=require('node:assert')
const vm=require('node:vm')
async function check(mode){
 const html=await (await fetch(url+'/sandbox')).text()
 const audit=await (await fetch(url+'/audit')).text()
 assert.equal((audit.match(/<summary>/g)||[]).length,30)
 for(const outcome of ['A1 · COMMITTED','B1 · BLOCKED','C1 · REVIEW'])assert(audit.includes(outcome))
 const trace=await (await fetch(url+'/traces.json')).json()
 assert.equal(trace.decisions.length,30)
 const rows=Array.from(audit.matchAll(/<summary>(.*?)<\/summary>/g),m=>({querySelector:()=>({textContent:m[1]})}))
 const select={},count={}
 vm.runInNewContext(audit.split('<script>')[1].split('</script>')[0],{document:{getElementById:id=>id==='outcome'?select:count,querySelectorAll:()=>rows}})
 for(const status of ['BLOCKED','REVIEW','COMMITTED','CLOSED','']){
  select.value=status
  select.onchange()
  assert.equal(rows.filter(r=>!r.hidden).length,trace.decisions.filter(d=>!status||d.status===status).length)
 }
 const ctx={location:{hash:'#'+require('crypto').randomBytes(10).toString('hex')},crypto:require('crypto'),document:{querySelectorAll:()=>[]},desk:{},badge:{},error:{},console,fetch:(path,opts)=>fetch(url+path,opts)}
 await vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],ctx)
 for(const op of ['support','queue',mode,'dispatch','approve','agent']){
  assert(ctx.desk.innerHTML.includes("step('"+op+"')"),ctx.error.textContent||op)
  await ctx.step(op)
 }
 if(process.env.RENDER)require("fs").writeFileSync(".runtime/"+mode+".html",html.split("<script>")[0].replace("Opening policy desk…",ctx.desk.innerHTML).replace('id="badge">','id="badge">'+ctx.badge.textContent))
 assert(ctx.desk.innerHTML.includes('escalate without promising'))
 assert.equal(ctx.desk.innerHTML.includes('BLOCKED'),mode==='correction')
 console.log(mode,'page JS + HTTP passed')
}
check('correction').then(()=>check('future'))
