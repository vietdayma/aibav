"""
Admin Event CRUD Router
Endpoints: /admin/events/...
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from server.core.database import get_db
from server.models.events import Event, EventRegistration
from server.services.chromadb_sync import sync_event_to_chromadb, delete_event_from_chromadb
from .schemas import EventCreateSchema, EventUpdateSchema

router = APIRouter(tags=["Admin — Events"])


def serialize_event(e: Event, db: Session = None) -> dict:
    registered = 0
    if db:
        registered = db.query(EventRegistration).filter(
            EventRegistration.event_name.ilike(f"%{e.name}%")
        ).count()
    return {
        "id": str(e.id),
        "event_id": e.event_id,
        "title": e.name,
        "date": e.start_date.isoformat() if e.start_date else None,
        "location": e.location,
        "capacity": 200,
        "registered": registered,
        "status": "upcoming" if (e.start_date and e.start_date > datetime.now()) else "ended",
        "category": "Sự kiện",
        "credit_points": e.point_reward or 0,
        "description": e.description,
        "banner_url": e.image_url,
        "is_active": e.is_active,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }


@router.get("/events")
def list_events(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Danh sách sự kiện với pagination."""
    q = db.query(Event)

    if search:
        q = q.filter(
            or_(Event.name.ilike(f"%{search}%"), Event.location.ilike(f"%{search}%"))
        )
    if status == "upcoming":
        q = q.filter(Event.start_date > datetime.now())
    elif status == "ended":
        q = q.filter(Event.start_date <= datetime.now())

    total = q.count()
    events = q.order_by(Event.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": [serialize_event(e, db) for e in events],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/events", status_code=201)
def create_event(data: EventCreateSchema, db: Session = Depends(get_db)):
    """Tạo sự kiện mới."""
    slug = data.title.lower().replace(" ", "_")[:30]
    event_id = f"evt_{slug}_{int(datetime.now().timestamp())}"

    new_event = Event(
        event_id=event_id,
        name=data.title,
        start_date=data.date,
        location=data.location,
        description=data.description,
        point_reward=data.credit_points,
        image_url=data.banner_url,
        is_active=True,
    )
    db.add(new_event)
    try:
        db.commit()
        db.refresh(new_event)
        sync_event_to_chromadb(new_event)
        return serialize_event(new_event)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/events/{event_id}")
def get_event(event_id: str, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.event_id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện")
    return serialize_event(event, db)


@router.patch("/events/{event_id}")
def update_event(event_id: str, data: EventUpdateSchema, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.event_id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện")

    mapping = {
        "title": "name", "date": "start_date", "credit_points": "point_reward",
        "banner_url": "image_url",
    }
    for key, value in data.dict(exclude_unset=True).items():
        db_key = mapping.get(key, key)
        setattr(event, db_key, value)

    try:
        db.commit()
        db.refresh(event)
        sync_event_to_chromadb(event)
        return serialize_event(event, db)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/events/{event_id}")
def delete_event(event_id: str, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.event_id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện")
    delete_event_from_chromadb(event.event_id)
    db.delete(event)
    db.commit()
    return {"message": f"Đã xóa sự kiện: {event.name}"}
