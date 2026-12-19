"""From root run PYTHONPATH=course-service:tests .venv/bin/python review/concurrency.py."""
import asyncio
from uuid import uuid4
from test_lab04 import client, prepare, admin, course_data
from src.infrastructure.memory import MemoryRepository
from src.services.courses import CoursesService
from src.services.outbox import dispatch_pending

async def main():
    repo=MemoryRepository()
    svc=CoursesService(repo)
    event=asyncio.Event()
    item=await svc.create_course(admin,course_data,uuid4())
    async def writer():
        async with repo.transaction():
            await repo.delete_course(item.id)
            event.set()
            await asyncio.sleep(10)
    task=asyncio.create_task(writer())
    await event.wait()
    reader=asyncio.create_task(svc.get_course(admin,item.id))
    await asyncio.sleep(0.01)
    assert not reader.done()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    assert await asyncio.wait_for(reader,1)==item
    print('Blocked concurrent read until rollback after task.cancel(): PASS')
    async with client(repo) as api:
        sid=await prepare(api)
        api.headers['Authorization']='Bearer professor'
        for kind in ['code','similarity']:
            res=await api.post(f'submissions/{sid}/checks/{kind}',headers={'Idempotency-Key':str(uuid4())})
            assert res.status_code==202
    calls=[]
    async def publish(msg):
        calls.append(msg.type.value)
        if msg.type.value=='CODE':
            raise TimeoutError
    for _ in range(2):
        try:
            await dispatch_pending(repo,publish)
        except TimeoutError:
            pass
    async with repo.transaction():
        print('Two dispatch attempts, CODE times out. Calls:',calls,'Pending:',[x.type.value for x in await repo.pending()])
asyncio.run(main())
