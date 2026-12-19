"""Run from root with PYTHONPATH=course-service .venv/bin/python review/probe.py."""
import asyncio,json,yaml,httpx,pytest
from pathlib import Path
from src.app import create_app
from src.infrastructure.config import Settings
from uuid import uuid4

def ops(doc):
    return {(method,path):op for path,spec in doc['paths'].items() for method,op in spec.items() if method in ('get','put','patch','post','delete')}
spec=ops(yaml.safe_load(Path('docs/openapi.yml').read_text()))
live=ops(json.loads(Path('review/runtime.json').read_text()))
print('Contract operations',len(spec),'missing',spec.keys()-live.keys(),'extra',live.keys()-spec.keys())
print('Different status sets',sum(set(live[k]['responses'])!=set(v['responses']) for k,v in spec.items()))
seen=set()
send=httpx.ASGITransport.handle_async_request
async def inspect(self,request):
    response=await send(self,request)
    for (m,p),op in spec.items():
        import re
        if request.method.lower()==m and re.fullmatch(re.sub(r'{[^}]+}',r'[^/]+',p),request.url.path) and response.status_code<300:
            seen.add((m,p))
    return response
httpx.ASGITransport.handle_async_request=inspect
assert pytest.main(['tests','-q','--no-cov'])==0
print('Operations without 2xx in tests',spec.keys()-seen)
httpx.ASGITransport.handle_async_request=send
async def probe():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app(Settings(demo_auth=True))),base_url='http://test/api/v1/') as c:
        for headers in ({},{'Authorization':'Bearer admin'}):
            r=await c.post('courses',headers=headers,json={})
            print('empty POST',r.status_code,r.json()['code'],r.headers['x-request-id']==r.json()['request_id'])
        r=await c.get('courses')
        print('No token',r.status_code,r.json()['code'],r.headers.get('www-authenticate'))
        c.headers.update({'Authorization':'Bearer admin','Idempotency-Key':str(uuid4())})
        data={'title':'Python','description':'Lab','professor_id':str(uuid4())}
        cid=(await c.post('courses',json=data)).json()['id']
        print('Delete', (await c.delete('courses/'+cid)).status_code)
        replay=await c.post('courses',json=data)
        print('Replay',replay.status_code,'same id',replay.json()['id']==cid,'GET',(await c.get('courses/'+cid)).status_code)
asyncio.run(probe())
