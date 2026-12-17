import hashlib
import secrets
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import HTTPException
from .db import Audit

hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe(32))

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def verify(hash_, password):
    try:
        return hasher.verify(hash_, password)
    except (VerificationError, InvalidHashError):
        return False

def audit(db, user_id, action):
    db.add(Audit(user_id=user_id, action=action))

def owned(db, model, id_, user_id):
    obj = db.query(model).filter_by(id=id_, user_id=user_id).first()
    if obj is None:
        raise HTTPException(404, 'Recurso não encontrado')
    return obj
