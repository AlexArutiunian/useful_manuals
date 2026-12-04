from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
import json
ROOT=Path(__file__).parent
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  path=self.path.split('?')[0]
  if path not in ('/auto.json','/source.json'):self.send_error(404);return
  body=(ROOT/('auto-profile.json' if path=='/auto.json' else 'provider-current.json')).read_bytes()
  self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)))
  self.send_header('profile-title','WolfPN AUTO' if path=='/auto.json' else 'WolfPN')
  self.send_header('profile-update-interval','1')
  try:
   for k,v in json.loads((ROOT/'provider-metadata.json').read_text()).items():
    if k.lower()=='subscription-userinfo':self.send_header(k,v)
  except (FileNotFoundError,ValueError):pass
  self.end_headers();self.wfile.write(body)
 def log_message(self,*a):pass
HTTPServer(('127.0.0.1',19876),Handler).serve_forever()
