"""Exercise retry semantics against the locally running demo server."""
import json
import unittest
import uuid
from urllib.error import HTTPError
from urllib.request import Request,urlopen

URL='http://127.0.0.1:8075/items'
def get_items():
    with urlopen(URL,timeout=3) as response:
        return {item['id']:item for item in json.load(response)}

def post(edit):
    req=Request(URL,data=json.dumps(edit).encode(),headers={'Content-Type':'application/json'})
    with urlopen(req,timeout=3) as response:
        return json.load(response)

class ProtocolTest(unittest.TestCase):
    def test_lost_acknowledgement_and_independent_items(self):
        original=get_items()
        def update(key):
            return dict(id=key,op=str(uuid.uuid4()),role='Inspector',base=original[key]['rev'],
                finding='Retested '+key)
        first=update('alarm')
        second=update('exit')
        accepted=post(first)
        self.assertEqual(accepted,post(first))
        self.assertEqual(post(second)['state'],'synced')
        self.assertEqual(get_items()['alarm']['rev'],original['alarm']['rev']+1)
        with self.assertRaises(HTTPError) as raised:
            post(dict(first,finding='A different operation'))
        self.assertEqual(raised.exception.code,409)

