"""Resume only acknowledged synthetic traces on the already-created reader conversation."""
import asyncio,json,os,sys,time,uuid,subprocess
from pathlib import Path
from verify_context import decode
from engine import digest,encode
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from proof import check
from verify_remote import verify_remote

async def run(f):
    manifest=json.loads((f/'manifest.json').read_text()); retrieval=json.loads((f/'retrieval.json').read_text()); rows=json.loads((f/'traces.json').read_text())['decisions']; key=manifest['run']; reader=retrieval['reader']; log=f/'calls.jsonl'; pack=str(uuid.UUID(os.environ['MEKO_PACK'])); session=str(uuid.uuid4()); agent='recall-reader'
    assert manifest['target']=='cloud' and len(rows)==30 and digest(retrieval['text'].encode())==manifest['hash']
    headers={'User-Agent':'RECALL/0.4','Authorization':'Bearer '+os.environ['MEKO_TOKEN']}
    async with streamablehttp_client('https://mcp.mekodata.ai/mcp',headers=headers) as (r,w,_):
        async with ClientSession(r,w) as c:
            await c.initialize()
            base=dict(agent_id=agent,datapack_id=pack,conversation_id=reader)
            got=decode(await c.call_tool('conversation_get',dict(**base,include_messages=True)))
            assert got['id']==reader and got['agent_id']==agent and key in got['title']
            prior=[json.loads(s) for s in log.read_text().splitlines()]; ack={x['ticket'] for x in prior if x['tool']=='conversation_add_message' and x['conversation']==reader}
            # Refuse ambiguous remote/local counts. This avoids replaying a record after an uncertain write.
            assert got['message_count']==len(ack)==len(got['messages']), (got['message_count'],len(ack))
            for m in got['messages']:
                assert any(m.get('input')==row['ticket']+' '+row['buyer']+' Ordered '+row['ordered']+' · '+row['support'] and row['ticket'] in ack for row in rows), 'Unexpected stored message'
            for row in rows:
                ticket=row['ticket']
                if ticket in ack:continue
                start=time.monotonic()
                resp=await c.call_tool('conversation_add_message',dict(**base,input=ticket+' '+row['buyer']+' Ordered '+row['ordered']+' · '+row['support'],output=json.dumps(row,ensure_ascii=False),metadata=json.dumps(dict(ticket=ticket)),seed=str(uuid.uuid5(uuid.NAMESPACE_URL,key+ticket))))
                if resp.isError: raise ValueError('Meko rejected decision '+ticket)
                result=decode(resp)
                if isinstance(result,dict) and result.get('error'):raise ValueError('Meko returned an error for '+ticket)
                event=dict(tool='conversation_add_message',agent=agent,pid=os.getpid(),session=session,ms=round((time.monotonic()-start)*1000,2),response_sha256=digest(encode(result)),conversation=reader,ticket=ticket,resumed=True)
                with log.open('a') as out:print(json.dumps(event),file=out)
                print('Recorded',ticket,flush=True)
            await verify_remote(c, f, pack, reader=reader, writer=retrieval['writer'])
            print('Verified 30 remote records',flush=True)
    summary=check(f);summary.update(remote_exact_records=30,remote_writer_turns=1);subprocess.run([sys.executable,'compare_audit.py',str(f)],check=True,stdout=subprocess.DEVNULL);(f/'complete.json').write_bytes(encode(summary));print('Evidence checks passed',summary,flush=True)
if __name__=='__main__':asyncio.run(run(Path(sys.argv[1])))
