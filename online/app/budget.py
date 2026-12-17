import os
from datetime import datetime, timezone
from sqlalchemy import update, case, and_
from fastapi import HTTPException
from .db import User

def reserve(db, user_id, amount):
    day = datetime.now(timezone.utc).date().isoformat()
    limit = int(os.getenv('DAILY_TOKEN_LIMIT','50000'))
    current = case((User.usage_day == day, User.used_tokens), else_=0)
    calls = case((User.usage_day == day, User.used_calls), else_=0)
    max_calls = int(os.getenv('DAILY_CALL_LIMIT','100'))
    rate = float(os.getenv('MAX_USD_PER_MILLION_TOKENS','0'))
    usd_limit = float(os.getenv('DAILY_USD_LIMIT','0'))
    if rate > 0 and usd_limit > 0:
        limit = min(limit, int(usd_limit * 1_000_000 / rate))
    result = db.execute(update(User).where(User.id == user_id, current + amount <= limit, calls < max_calls)
        .values(usage_day=day, used_tokens=current + amount, used_calls=calls + 1))
    if result.rowcount != 1:
        raise HTTPException(429, 'Limite diário de tokens atingido')
    # Conservative reservation remains charged even on errors or cancellation.
