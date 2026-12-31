import os, json, base64, asyncio, uuid

def transfer(db,op,h,receipts,body=None):
    if backend()=='Meko HTTPS':
        return remote(op,h,body,receipts)
    if os.getenv('RECALL_MCP'):
        return asyncio.run(mcp(op,h,body))
    if op=='put':
        db.execute('INSERT OR IGNORE INTO artifacts VALUES(?,?)',(h,body))
    else:
        return db.execute('SELECT body FROM artifacts WHERE hash=?',(h,)).fetchone()[0]

async def mcp(op,h,body):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    headers={'Authorization':'Bearer '+os.environ['MEKO_TOKEN']}
    args=dict(datapack_id=os.environ['MEKO_PACK'],agent_id='recall-'+op,conversation_id=str(uuid.uuid4()))
    if op=='put':
        args.update(filename=h+'.json',content_type='application/json',content_base64=base64.b64encode(body).decode())
    else:
        args.update(content_hash=h)
    async with streamablehttp_client(os.environ['RECALL_MCP'],headers=headers) as (reader,writer,_):
        async with ClientSession(reader,writer) as client:
            await client.initialize()
            res=await client.call_tool('artifact_'+op,args)
            if res.isError: raise ValueError()
            data=res.structuredContent or json.loads(res.content[0].text)
            if op=='get': return base64.b64decode(data['content_base64'],validate=True)
            if data['content_hash']!=h: raise ValueError()

def backend():
    if os.getenv('RECALL_REST'):
        if os.getenv('RECALL_MCP') or os.environ['RECALL_REST']!='1':
            raise ValueError('Select only one Meko transport')
        return 'Meko HTTPS'
    return 'Meko MCP' if os.getenv('RECALL_MCP') else 'Local SQLite'

def remote(op,h,body,receipts):
    import urllib.request as http
    import hashlib
    class NoRedirect(http.HTTPRedirectHandler):
        def redirect_request(self,*args):
            raise ValueError('Meko redirect rejected')
    pack=str(uuid.UUID(os.environ['MEKO_PACK']))
    url='https://api.mekodata.ai/api/v1/datapacks/'+pack+'/artifacts'
    payload=None
    if op=='put':
        payload=json.dumps(dict(filename=h+'.json',content_type='application/json',
                                content_base64=base64.b64encode(body).decode())).encode()
    else:
        url+='/'+h
    req=http.Request(url,data=payload,headers={'Authorization':'Bearer '+os.environ['MEKO_TOKEN'],
                     'User-Agent':'RECALL/0.2','Content-Type':'application/json'})
    with http.build_opener(NoRedirect).open(req,timeout=15) as res:
        status=res.status
        data=json.load(res)['data']
    if status!=(201 if op=='put' else 200) or data['content_hash']!=h or not data['artifact_id']:
        raise ValueError('Meko receipt mismatch')
    if op=='get':
        body=base64.b64decode(data.get('content_base64') or data['content_base64_large'],validate=True)
        if receipts[-1]['artifact_id']!=data['artifact_id']:
            raise ValueError('Unexpected artifact')
    if hashlib.sha256(body).hexdigest()!=h or len(body)!=data['size_bytes']:
        raise ValueError('Artifact bytes mismatch')
    receipts.append(dict(op=op,status=status,artifact_id=data['artifact_id'],sha256=h,pid=os.getpid()))
    return body
