#!/usr/bin/python3
"""Refresh a validated multi-country Happ profile. Credentials stay in private files."""
import pathlib,json,urllib.request,copy,hashlib,subprocess,os,time
ROOT=pathlib.Path(__file__).resolve().parent
CORE='/opt/happ/bin/core/xray'
def save(path,data):
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_bytes(data);tmp.chmod(0o600);os.replace(tmp,path)
def build(profiles):
 if not isinstance(profiles,list) or len(profiles)<5:raise ValueError('Provider returned an incomplete subscription; retaining working config')
 nodes=[];seen=set();labels={}
 for profile in profiles:
  if not any(word in profile.get('remarks','').lower() for word in ('🇱🇻','🇳🇱','🇵🇱','🇫🇮','латви','нидерланд','польш','финлянд')):continue
  for outbound in profile.get('outbounds',[]):
   if outbound.get('protocol') not in ('vless','vmess','trojan','shadowsocks','hysteria'):continue
   if outbound.get('proxySettings') or outbound.get('streamSettings',{}).get('sockopt',{}).get('dialerProxy'):continue
   o=copy.deepcopy(outbound);identity=json.dumps({k:v for k,v in o.items() if k!='tag'},sort_keys=True)
   if identity in seen:continue
   seen.add(identity);tag='auto-node-%03d'%len(nodes);labels[tag]={'profile':profile.get('remarks'),'node':o.get('tag')};o['tag']=tag
   o.setdefault('streamSettings',{}).setdefault('sockopt',{})['interface']='enp2s0'
   nodes.append(o)
 if len(nodes)<10:raise ValueError('Too few eligible servers; retaining working config')
 j=copy.deepcopy(profiles[0]);j['remarks']='AUTO • WolfPN • быстрый сервер';j['meta']=None
 j['outbounds']=nodes+[{'tag':'direct','protocol':'freedom','streamSettings':{'sockopt':{'interface':'enp2s0'}}},{'tag':'block','protocol':'blackhole'}]
 tags=[x['tag'] for x in nodes]
 j['routing']['balancers']=[{'tag':'wolf-auto','selector':tags,'fallbackTag':tags[0],'strategy':{'type':'leastLoad','settings':{'baselines':['500ms'],'expected':1,'maxRTT':'3s','tolerance':.3}}}]
 rules=[]
 for rule in j['routing'].get('rules',[]):
  if 'balancerTag' in rule:rule['balancerTag']='wolf-auto'
  if rule.get('outboundTag') not in (None,'direct','block'):continue
  rules.append(rule)
 j['routing']['rules']=rules
 j.pop('observatory',None);j['burstObservatory']={'subjectSelector':tags,'pingConfig':{'destination':'https://www.gstatic.com/generate_204','httpMethod':'GET','interval':'2m','sampling':2,'timeout':'3s'}}
 return j,labels
try:
 headers=json.loads((ROOT/'provider-headers.json').read_text());url=(ROOT/'local-subscription-url').read_text().strip()
 error=None
 for proxy in ('http://127.0.0.1:10809',None,'http://127.0.0.1:10809'):
  try:
   opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':proxy} if proxy else {}))
   with opener.open(urllib.request.Request(url,headers=headers),timeout=15) as r:
    body=r.read(8*1024*1024)
    metadata={k:v for k,v in r.headers.items() if k.lower() in ('subscription-userinfo','profile-title','profile-update-interval','support-url')}
   error=None;break
  except Exception as exc:error=exc
 if error:raise error
 profiles=json.loads(body);config,labels=build(profiles)
 check=copy.deepcopy(config);check['inbounds']=[{'tag':'test-socks','listen':'127.0.0.1','port':10818,'protocol':'socks','settings':{'auth':'noauth','udp':True}}];check['log']={'loglevel':'warning'}
 save(ROOT/'auto-test.json',json.dumps(check,ensure_ascii=False).encode())
 r=subprocess.run([CORE,'run','-test','-config',str(ROOT/'auto-test.json')],cwd='/opt/happ/bin/core',capture_output=True,timeout=30)
 if r.returncode:raise ValueError('Xray rejected the new subscription; retaining working config')
 new=json.dumps([config],ensure_ascii=False,indent=2).encode();target=ROOT/'auto-profile.json';changed=not target.exists() or target.read_bytes()!=new
 if changed:
  if target.exists():save(ROOT/'auto-profile.previous.json',target.read_bytes())
  save(target,new)
 save(ROOT/'provider-current.json',body)
 save(ROOT/'provider-metadata.json',json.dumps(metadata).encode())
 save(ROOT/'nodes.json',json.dumps(labels,ensure_ascii=False,indent=2).encode())
 state={'ok':True,'updated':time.strftime('%Y-%m-%d %H:%M:%S%z'),'sourceProfiles':len(profiles),'eligibleNodes':len(labels),'changed':changed,'sha256':hashlib.sha256(new).hexdigest(),'selection':'native Xray leastLoad, latency and failed probes; not maximum bandwidth guarantee','probeInterval':'2m','sampling':2,'allowedCountries':['Latvia','Netherlands','Poland','Finland']}
 save(ROOT/'refresh-status.json',json.dumps(state,ensure_ascii=False,indent=2).encode())
 print('Subscription refreshed:',len(profiles),'profiles,',len(labels),'unique candidate nodes; changed=',changed)
except Exception as e:
 # Never print a subscription URL, response body or request headers on failure.
 save(ROOT/'refresh-status.json',json.dumps({'ok':False,'updated':time.strftime('%Y-%m-%d %H:%M:%S%z'),'error':type(e).__name__,'workingConfigurationRetained':True}).encode())
 print('Refresh failed; previous working configuration retained:',type(e).__name__)
 raise SystemExit(1)
