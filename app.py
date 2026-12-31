import json,sys,subprocess
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from engine import run,encode
class Handler(BaseHTTPRequestHandler):
    def reply(self,data,mime,status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path=='/': self.reply(Path('RECALL.html').read_bytes(),'text/html')
        elif self.path=='/sandbox': self.reply(Path('sandbox.html').read_bytes(),'text/html')
        elif self.path=='/audit': self.reply(Path('sample/audit.html').read_bytes(),'text/html')
        elif self.path=='/traces.json': self.reply(Path('sample/traces.json').read_bytes(),'application/json')
        else: self.send_error(404)
    def do_POST(self):
        if self.path!='/step' or self.headers.get('Content-Type')!='application/json' or self.headers.get('Host')!='127.0.0.1:8765':
            return self.send_error(403)
        data=self.rfile.read(min(1024,int(self.headers['Content-Length'])))
        try:
            result=subprocess.check_output([sys.executable,'app.py','worker'],input=data,timeout=40)
            self.reply(result,'application/json')
        except subprocess.SubprocessError: self.reply(b'{}','application/json',409)
if __name__=='__main__':
    if len(sys.argv)>1:
        sys.stdout.buffer.write(encode(run(**json.load(sys.stdin))))
    else:
        ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
