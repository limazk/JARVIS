import asyncio
import logging
from sqlalchemy import select, update
from fastapi import HTTPException
from .db import Session, Task, Slot, uid, now
from .budget import reserve
from . import provider

LEASE_SECONDS=180

def claim():
    with Session.begin() as db:
        t=now()
        # Expired work is failed. A human may explicitly resubmit it.
        db.execute(update(Task).where(Task.state=='running',Task.expires<t).values(state='error',result='Worker interrompido',lease=None))
        slot=db.scalars(select(Slot).where((Slot.lease==None)|(Slot.expires<t)).order_by(Slot.id).with_for_update(skip_locked=True)).first()
        if not slot: return None
        candidates=db.scalars(select(Task).where(Task.state=='pending').order_by(Task.created).with_for_update(skip_locked=True)).all()
        for task in candidates:
            if task.dependency:
                dep=db.get(Task,task.dependency)
                if not dep or dep.user_id!=task.user_id or dep.state!='complete':
                    if not dep or dep.state in ('error','cancelled'):
                        task.state='error'; task.result='Dependência indisponível'
                    continue
            try:
                reserve(db,task.user_id,len(task.prompt.encode())+1200)
            except HTTPException:
                task.state='error'; task.result='Orçamento esgotado'; continue
            lease=uid()
            # Conditional writes also fence concurrent SQLite workers.
            r=db.execute(update(Slot).where(Slot.id==slot.id,(Slot.lease==None)|(Slot.expires<t)).values(lease=lease,expires=t+LEASE_SECONDS))
            if not r.rowcount: return None
            task.state='running'; task.lease=lease; task.expires=t+LEASE_SECONDS; task.attempts+=1
            return task.id,lease,(task.prompt + ('\nResultado da etapa anterior:\n'+dep.result[:4000] if task.dependency else '')),task.role
    return None

def finish(tid,lease,state,result):
    with Session.begin() as db:
        db.execute(update(Task).where(Task.id==tid,Task.lease==lease,Task.state=='running').values(state=state,result=result,lease=None,expires=None))
        db.execute(update(Slot).where(Slot.lease==lease).values(lease=None,expires=None))

async def run_one(job):
    tid,lease,prompt,role=job
    try:
        work=asyncio.create_task(provider.complete_task(prompt,role))
        while not work.done():
            await asyncio.wait({work},timeout=1)
            with Session() as db:
                task=db.get(Task,tid)
                active=task and task.state=='running' and task.lease==lease and task.expires>now()
            if not active:
                work.cancel()
                try: await work
                except asyncio.CancelledError: pass
                finish(tid,lease,'cancelled',''); return
        finish(tid,lease,'complete',work.result())
    except Exception:
        finish(tid,lease,'error','Falha no provedor')

async def main():
    running=set()
    while True:
        for t in list(running):
            if t.done():
                running.remove(t)
                if not t.cancelled() and t.exception(): logging.error('Worker task failed')
        try:
            if len(running)<3:
                job=claim()
                if job: running.add(asyncio.create_task(run_one(job)))
        except Exception:
            logging.exception('Queue unavailable')
        await asyncio.sleep(0.5)

if __name__=='__main__':
    asyncio.run(main())
