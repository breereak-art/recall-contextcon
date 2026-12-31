"""Offline test of documented REST envelopes. No network or Meko evidence."""
import unittest,os,base64,hashlib,json,uuid
from unittest.mock import patch,MagicMock
from memory import remote
class Envelopes(unittest.TestCase):
    @patch.dict(os.environ,MEKO_TOKEN='offline',MEKO_PACK=str(uuid.uuid4()))
    @patch('urllib.request.build_opener')
    def test_contract(self,build):
        h=hashlib.sha256(b'hello').hexdigest()
        data=dict(content_hash=h,artifact_id='fixture',size_bytes=5)
        def reply(code):
            resp=build.return_value.open.return_value.__enter__.return_value
            resp.status=code
            resp.read.return_value=json.dumps(dict(data=data)).encode()
        receipts=[]
        reply(201)
        remote('put',h,b'hello',receipts)
        request=build.return_value.open.call_args.args[0]
        self.assertEqual(json.loads(request.data)['content_base64'],'aGVsbG8=')
        data['content_base64']='aGVsbG8='
        reply(200)
        self.assertEqual(remote('get',h,None,receipts),b'hello')
        self.assertEqual(build.return_value.open.call_args.args[0].get_method(),'GET')
        data['content_base64']='d29ybGQ='
        reply(200)
        with self.assertRaises(ValueError):remote('get',h,None,receipts)
        self.assertEqual(len(receipts),2)
if __name__=='__main__':unittest.main()
