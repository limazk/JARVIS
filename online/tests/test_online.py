import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.db import Base, make_engine, User, Slot, Task
from app.security import hasher
from app import main, worker, provider

@pytest.fixture
def env(tmp_path,monkeypatch):
    engine=make_engine('sqlite:///'+str(tmp_path/'test.db'))
    Base.metadata.create_all(engine)
    factory=sessionmaker(engine,expire_on_commit=False)
    monkeypatch.setattr(main,'Session',factory)
    monkeypatch.setattr(worker,'Session',factory)
    with factory.begin() as db:
        db.add_all([User(email='a@example.org',password=hasher.hash('long password a')),
                    User(email='b@example.org',password=hasher.hash('long password b'))])
        db.add_all([Slot(id=i) for i in range(1,4)])
    client=TestClient(main.app,headers={'X-Jarvis-Request':'1'})
    yield client,factory
    client.close();engine.dispose()

def login(client,who='a'):
    assert client.post('/api/login',json={'email':who+'@example.org','password':'long password '+who}).status_code==200

def test_auth_and_ownership(env):
    c,_=env
    assert c.get('/api/memories').status_code==401
    assert c.post('/api/login',headers={'X-Jarvis-Request':'0'},json={'email':'a@example.org','password':'x'}).status_code==403
    login(c)
    mid=c.post('/api/memories',json={'content':'private'}).json()['id']
    assert c.post('/api/logout').status_code==200
    login(c,'b')
    assert c.get('/api/memories').json()==[]
    assert c.delete('/api/memories/'+mid).status_code==404
    assert c.post('/api/sessions/revoke').status_code==200
    assert c.get('/api/config').status_code==401

def test_stream_and_persistence(env,monkeypatch):
    c,_=env;login(c)
    async def fake(*args):
        yield 'Olá'
        yield ' mundo'
    monkeypatch.setattr(provider,'stream_reply',fake)
    cid=c.post('/api/conversations',json={'name':'test'}).json()['id']
    model=c.get('/api/config').json()['models'][0]
    r=c.post('/api/conversations/'+cid+'/chat',json={'content':'Oi','model':model})
    assert r.status_code==200 and 'delta' in r.text
    msgs=c.get('/api/conversations/'+cid+'/messages').json()
    assert msgs[-1]=={'role':'assistant','content':'Olá mundo','state':'complete'}

def test_memory_dedup_and_budget(env,monkeypatch):
    c,_=env;login(c)
    one=c.post('/api/memories',json={'content':'hello'}).json()
    assert c.post('/api/memories',json={'content':'HELLO'}).json()==one
    monkeypatch.setenv('DAILY_TOKEN_LIMIT','1')
    cid=c.post('/api/conversations',json={'name':'test'}).json()['id']
    model=c.get('/api/config').json()['models'][0]
    assert c.post('/api/conversations/'+cid+'/chat',json={'content':'hello','model':model}).status_code==429

def test_slots_cancel_and_dependency(env):
    c,f=env;login(c)
    for _ in range(4):
        assert c.post('/api/tasks',json={'role':'research','prompt':'test'}).status_code==200
    jobs=[worker.claim() for _ in range(3)]
    assert all(jobs) and worker.claim() is None
    assert c.post('/api/tasks/'+jobs[0][0]+'/cancel').status_code==200
    worker.finish(jobs[0][0],jobs[0][1],'complete','stale')
    with f() as db: assert db.get(Task,jobs[0][0]).state=='cancelled'
    assert worker.claim()
    plan=c.post('/api/plans',json={'goal':'goal'}).json()['tasks']
    assert len(plan)==6
    assert c.post('/api/tasks/'+plan[-1]+'/approval?approved=false').status_code==200

def test_expired_lease(env):
    c,f=env;login(c)
    tid=c.post('/api/tasks',json={'role':'analysis','prompt':'x'}).json()['id']
    job=worker.claim()
    with f.begin() as db: db.get(Task,tid).expires=0
    worker.claim()
    with f() as db: assert db.get(Task,tid).state=='error'
    worker.finish(tid,job[1],'complete','late')

def test_device_revocation(env):
    c,_=env;login(c)
    d=c.post('/api/devices',json={'name':'PC'}).json()
    h={'Authorization':'Bearer '+d['token']}
    assert c.post('/device/poll',headers=h).status_code==200
    assert c.post('/api/devices/'+d['id']+'/stat',json={'root':'docs','path':'../secret'}).status_code==422
    assert c.post('/api/devices/'+d['id']+'/stat',json={'root':'docs','path':'file.txt'}).status_code==200
    assert len(c.post('/device/poll',headers=h).json()['jobs'])==1
    assert c.post('/api/devices/'+d['id']+'/revoke').status_code==200
    assert c.post('/device/poll',headers=h).status_code==401

def test_opt_in_memory_and_attachment(env,monkeypatch):
    c,_=env;login(c)
    async def fake(*args): yield 'ok'
    monkeypatch.setattr(provider,'stream_reply',fake)
    assert c.put('/api/settings?auto_memory=true').status_code==200
    cid=c.post('/api/conversations',json={'name':'test'}).json()['id']
    aid=c.post('/api/attachments',json={'name':'notes.txt','content':'hello'}).json()['id']
    model=c.get('/api/config').json()['models'][0]
    assert c.post('/api/conversations/'+cid+'/chat',json={'content':'lembre que gosto de física','model':model,'attachment_ids':[aid]}).status_code==200
    assert len(c.get('/api/memories').json())==1
    assert c.delete('/api/attachments/'+aid).status_code==200
    login(c,'b')
    assert c.post('/api/conversations/'+cid+'/chat',json={'content':'x','model':model}).status_code==404
