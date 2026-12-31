"""Local-only OAuth callback. No token files, callback logging or client configuration."""
import asyncio,webbrowser,logging
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import urlsplit,parse_qs
from mcp.client.auth import OAuthClientProvider
from mcp.shared.auth import OAuthClientMetadata
from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession

class Memory:
    tokens=client=None
    async def get_tokens(self): return self.tokens
    async def set_tokens(self,tokens): self.tokens=tokens
    async def get_client_info(self):return self.client
    async def set_client_info(self,client_info):self.client=client_info

class Callback(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        url=urlsplit(self.path)
        if url.path!='/callback' or self.headers.get('Host')!='127.0.0.1:'+str(self.server.server_port):
            return self.send_error(404)
        params=parse_qs(url.query)
        self.server.answer=(params.get('code',[''])[0],params.get('state',[None])[0])
        self.send_response(200)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        self.wfile.write(b'RECALL received a response. Return to your terminal for the verification result.')

async def login():
    url='https://mcp.mekodata.ai/mcp'
    mem=Memory()
    with HTTPServer(('127.0.0.1',0),Callback) as server:
        server.answer=None
        server.timeout=180
        async def redirect(link):
            if urlsplit(link).netloc!='mcp.mekodata.ai' or urlsplit(link).scheme!='https':
                raise ValueError('Unexpected authorization endpoint')
            if not webbrowser.open(link): raise ValueError('No browser available')
        async def callback():
            await asyncio.to_thread(server.handle_request)
            if not server.answer or not server.answer[0]:raise ValueError('No authorization')
            return server.answer
        meta=OAuthClientMetadata(client_name='RECALL synthetic verification',
              redirect_uris=[f'http://127.0.0.1:{server.server_port}/callback'],
              token_endpoint_auth_method='client_secret_post',scope='openid')
        provider=OAuthClientProvider(server_url=url,client_metadata=meta,storage=mem,
                    redirect_handler=redirect,callback_handler=callback)
        async with streamablehttp_client(url,auth=provider) as (r,w,_):
            async with ClientSession(r,w) as c:await c.initialize()
        if not mem.tokens:raise ValueError('No OAuth token received')
        return mem.tokens.access_token

if __name__=='__main__':
    import os,sys,subprocess
    logging.disable(logging.CRITICAL)
    try:token=asyncio.run(login())
    except Exception:sys.exit('OAuth could not complete. Check local browser permissions and Meko support for loopback clients. No proof claimed.')
    env=dict(os.environ,MEKO_TOKEN=token,RECALL_TARGET='cloud')
    sys.exit(subprocess.call([sys.executable,'verify_context.py','--approve-synthetic'],env=env))
