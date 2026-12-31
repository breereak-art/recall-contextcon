"""Explicit Meko cloud proof. Requires an authorized isolated test datapack."""
import asyncio,os,uuid,sys,json,subprocess,time,getpass
from pathlib import Path
from engine import digest,encode
from audit import batch,RULE
from mcp import ClientSession
from verify_remote import verify_remote
from mcp.client.streamable_http import streamablehttp_client

def strings(x):
    if isinstance(x,str): yield x
    elif isinstance(x,dict):
        for v in x.values(): yield from strings(v)
    elif isinstance(x,list):
        for v in x: yield from strings(v)

def extract(result,expected):
    for s in strings(result):
        if digest(s.encode())==expected:return s
        for line in s.splitlines():
            if digest(line.strip().encode())==expected:return line.strip()
    raise ValueError('Exact approved correction unavailable. Gate remains closed.')

def decode(res):
    if res.isError: raise ValueError('Meko rejected tool call')
    if res.structuredContent:return res.structuredContent
    texts=[]
    for c in res.content:
        if c.type=='text':
            try: texts.append(json.loads(c.text))
            except ValueError: texts.append(c.text)
    if not texts: raise ValueError('Empty MCP result')
    return texts[0] if len(texts)==1 else texts

async def worker(folder,role):
    manifest=json.loads((folder/'manifest.json').read_text())
    key=manifest['run']
    pack=str(uuid.UUID(os.environ['MEKO_PACK']))
    agent='recall-'+role
    session=str(uuid.uuid4())
    headers={'User-Agent':'RECALL/0.4','Authorization':'Bearer '+os.environ['MEKO_TOKEN']}
    url={'local':'http://127.0.0.1:7777/mcp','cloud':'https://mcp.mekodata.ai/mcp'}[manifest['target']]
    async with streamablehttp_client(url,headers=headers) as (r,w,_):
        async with ClientSession(r,w) as c:
            await c.initialize()
            available={t.name for t in (await c.list_tools()).tools}
            if not {'conversation_create','conversation_add_message','context_search'}<=available:
                raise ValueError('Required MCP conversation tools unavailable')
            async def call(name,**args):
                start=time.monotonic()
                res=decode(await c.call_tool(name,dict(agent_id=agent,datapack_id=pack,**args)))
                event=dict(tool=name,agent=agent,pid=os.getpid(),session=session,
                    ms=round((time.monotonic()-start)*1000,2),response_sha256=digest(encode(res)),
                    conversation=args.get('conversation_id'),ticket=(json.loads(args['metadata']).get('ticket') if isinstance(args.get('metadata'),str) else None))
                with (folder/'calls.jsonl').open('a') as f: print(json.dumps(event),file=f)
                if any('quota_exceeded' in x for x in strings(res)): raise ValueError('Quota exhausted')
                return res
            created=await call('conversation_create',title='RECALL synthetic '+key,session_id=session)
            obj=created.get('data',created)
            conv=obj.get('conversation_id') or obj.get('id') or obj.get('conversation',{}).get('id')
            if not conv: raise ValueError('Unknown conversation envelope')
            if role=='writer':
                approval='RECALL '+key+' APPROVED '+RULE
                if digest(approval.encode())!=manifest['hash']: raise ValueError('Policy changed')
                await call('conversation_add_message',conversation_id=conv,input=approval,
                           output='Approved after review of the synthetic R4 correction. Preserve eligible older orders.',
                           seed=str(uuid.uuid5(uuid.NAMESPACE_URL,key)))
                (folder/'writer.json').write_bytes(encode(dict(id=conv,pid=os.getpid())))
                return
            writer=json.loads((folder/'writer.json').read_text())
            if writer['id']==conv or writer['pid']==os.getpid(): raise ValueError('Session was reused')
            for delay in (0,3,8,15):
                await asyncio.sleep(delay)
                result=await call('context_search',conversation_id=conv,query='RECALL '+key+' approved refund correction R4',
                                  force_source='conversation',limit=5)
                try: text=extract(result,manifest['hash'])
                except ValueError:continue
                break
            else: raise ValueError('No exact context hit. No gate execution.')
            prefix='RECALL '+key+' APPROVED '
            if not text.startswith(prefix):raise ValueError('Wrong scope')
            (folder/'retrieval.json').write_bytes(encode(dict(reader=conv,writer=writer['id'],text=text,
                response_sha256=digest(encode(result)),pid=os.getpid())))
            doc=batch(folder,text[len(prefix):],key,live=True)
            for row in doc['decisions']:
                await call('conversation_add_message',conversation_id=conv,
                           input=row['ticket']+' '+row['buyer']+' Ordered '+row['ordered']+' · '+row['support'],
                           output=json.dumps(row,ensure_ascii=False),metadata=json.dumps(dict(ticket=row['ticket'])),
                           seed=str(uuid.uuid5(uuid.NAMESPACE_URL,key+row['ticket'])))
            await verify_remote(c, folder, pack, reader=conv, writer=writer['id'])
            from proof import check
            summary=check(folder)
            summary['remote_exact_records']=30
            summary['remote_writer_turns']=1
            subprocess.run([sys.executable,'compare_audit.py',str(folder)],check=True,stdout=subprocess.DEVNULL)
            (folder/'complete.json').write_bytes(encode(summary))
            print('Evidence checks passed',summary,flush=True)
            print('Open', (folder/'audit.html').resolve().as_uri(),flush=True)
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('reader','writer'):
        try: asyncio.run(worker(Path(sys.argv[2]),sys.argv[1]))
        except Exception as e:
            while isinstance(e,BaseExceptionGroup):e=e.exceptions[0]
            status=getattr(getattr(e,'response',None),'status_code','')
            detail=str(e) if type(e)==ValueError and 'Meko' in str(e) and len(str(e))<70 else type(e).__name__
            sys.exit(f'{sys.argv[1]} stopped ({detail} {status}). Inspect the run folder and portal before retrying.')
    elif sys.argv[1:]==['--approve-synthetic']:
        os.environ['MEKO_PACK']=str(uuid.UUID(os.getenv('MEKO_PACK') or input('Dedicated datapack UUID: ').strip()))
        os.environ['MEKO_TOKEN']=os.getenv('MEKO_TOKEN') or getpass.getpass('Local hidden key prompt: ').strip()
        if not os.environ['MEKO_TOKEN']:sys.exit('Missing credential')
        key=uuid.uuid4().hex
        target=os.getenv('RECALL_TARGET','cloud')
        folder=Path(target+'-'+key)
        folder.mkdir()
        (folder/'manifest.json').write_bytes(encode(dict(run=key,target=target,hash=digest(('RECALL '+key+' APPROVED '+RULE).encode()))))
        print(folder,flush=True)
        for role in ('writer','reader'):
            subprocess.run([sys.executable,__file__,role,str(folder)],check=True,timeout=300)
    else: print('Read README first. Explicit approval required for 31 synthetic Meko turns.\n'+RULE)
