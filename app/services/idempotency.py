from app.models.idempotency import IdempotencyKey
from datetime import datetime


def reserve_key(db, key, owner_id=None, endpoint=None, request_id=None):
    ek = db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()
    if ek:
        return ek

    ek = IdempotencyKey(
        key=key,
        owner_id=owner_id,
        endpoint=endpoint,
        request_id=request_id
    )
    db.add(ek)
    db.commit()
    return ek


def exists_key(db, key):
    return db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first() is not None
