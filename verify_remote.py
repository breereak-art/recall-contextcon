"""Read back all exact decision records after the provider's indexing delay."""
import asyncio,json
from engine import digest,encode

def unpack(res):
    if res.isError:raise ValueError('Meko remote readback failed')
    if res.structuredContent:return res.structuredContent
    vals=[json.loads(x.text) for x in res.content if x.type=='text']
    if len(vals)!=1:raise ValueError('Unexpected readback envelope')
    return vals[0]

async def verify_remote(client,folder,pack,reader,writer):
    rows=json.loads((folder/'traces.json').read_text())['decisions']
    expected={x['ticket']+' '+x['buyer']+' Ordered '+x['ordered']+' · '+x['support']:x for x in rows}
    approval=json.loads((folder/'retrieval.json').read_text())['text']
    answers={}
    for delay in (0,2,4,8,16):
        await asyncio.sleep(delay)
        answers={}
        for role,cid in [('reader',reader),('writer',writer)]:
            data=unpack(await client.call_tool('conversation_get',dict(agent_id='recall-'+role,datapack_id=pack,conversation_id=cid,include_messages=True,limit=100)))
            if data.get('id')!=cid:raise ValueError('Wrong remote conversation')
            messages=data.get('messages',[]); entry=dict(count=data.get('message_count'),returned=len(messages),response_sha256=digest(encode(data)))
            if role=='reader':
                match=[]
                for message in messages:
                    row=expected.get(message.get('input'))
                    if row is None:continue
                    v=message.get('output')
                    try:v=json.loads(v) if isinstance(v,str) else v
                    except ValueError:continue
                    if v==row:match.append(row['ticket'])
                entry['exact_tickets']=sorted(set(match));entry['duplicate_exact_records']=len(match)-len(set(match))
            else:entry['exact_approval']=any(m.get('input')==approval for m in messages)
            answers[role]=entry
        if (answers['reader']['count']==answers['reader']['returned']==len(answers['reader']['exact_tickets'])==30 and answers['reader']['duplicate_exact_records']==0 and answers['writer']['count']==answers['writer']['returned']==1 and answers['writer']['exact_approval']):
            (folder/'remote-verification.json').write_bytes(encode(answers));return answers
    (folder/'remote-verification.json').write_bytes(encode(answers));raise ValueError('Remote readback incomplete. Do not retry writes.')
