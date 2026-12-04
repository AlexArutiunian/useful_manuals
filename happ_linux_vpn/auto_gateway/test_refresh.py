import pathlib,ast,copy,json,tempfile,subprocess,threading,http.server,hashlib,urllib.parse
p=pathlib.Path(__file__).resolve().parent;src=p/'refresh.py'
# Load only definitions, without running a refresh against production.
tree=ast.parse(src.read_text());defs=ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef))],type_ignores=[]);ns={};exec(compile(defs,str(src),'exec'),ns)
profiles=[]
for name in ['🇱🇻 Latvia','🇳🇱 Netherlands','🇵🇱 Poland','🇫🇮 Finland','🇺🇸 USA']:
 profiles.append({'remarks':name,'routing':{'rules':[{'type':'field','network':'tcp,udp','balancerTag':'old'}]},'outbounds':[{'tag':str(i),'protocol':'vless','settings':{'test':name+str(i)}} for i in range(3)]})
j,labels=ns['build'](profiles);assert len(labels)==12 and not any('USA' in v['profile'] for v in labels.values());assert all(o['streamSettings']['sockopt']['interface']=='enp2s0' for o in j['outbounds'] if o['protocol']=='vless');assert j['routing']['rules'][0]['balancerTag']=='wolf-auto'
# A real HTTP response with incomplete subscription must leave the working profile byte-for-byte unchanged.
class H(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  b=json.dumps(profiles[:2]).encode();self.send_response(200);self.end_headers();self.wfile.write(b)
 def log_message(self,*a):pass
server=http.server.HTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
with tempfile.TemporaryDirectory() as td:
 q=pathlib.Path(td);(q/'refresh.py').write_bytes(src.read_bytes());(q/'local-subscription-url').write_text('http://127.0.0.1:'+str(server.server_port)+'/sub');(q/'provider-headers.json').write_text('{}');before=b'previous working profile';(q/'auto-profile.json').write_bytes(before)
 r=subprocess.run(['python3',str(q/'refresh.py')],capture_output=True,timeout=10);assert r.returncode==1 and (q/'auto-profile.json').read_bytes()==before;assert json.loads((q/'refresh-status.json').read_text())['workingConfigurationRetained']
server.shutdown()
for f in [p/'refresh.py',p/'feed.py']:ast.parse(f.read_text())
print('PASS: country filter, interface binding, routing and retaining working profile on incomplete HTTP response')
