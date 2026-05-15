"""
Admin Scholarship CRUD Router
Endpoints: /admin/scholarships/...
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from server.core.database import get_db
from server.models.scholarship import Scholarship
from server.services.chromadb_sync import sync_scholarship_to_chromadb, delete_scholarship_from_chromadb
from .schemas import ScholarshipCreateSchema, ScholarshipUpdateSchema

router = APIRouter(tags=["Admin — Scholarships"])


from server.models.scholarship import ScholarshipApplication

def serialize_scholarship(s: Scholarship, db=None) -> dict:
    return {
        "id": str(s.id),
        "title": s.title,
        "provider": s.provider,
        "amount": s.amount,
        "description": s.description,
        "deadline": s.deadline.isoformat() if s.deadline else None,
        "gpa_required": s.gpa_required,
        "category": s.category,
        "status": s.status,
        "applicants": db.query(ScholarshipApplication).filter(ScholarshipApplication.scholarship_id == s.scholarship_id).count() if db else s.applicant_count,
        "banner_url": s.banner_url,
        "is_active": s.is_active,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


@router.get("/scholarships")
def list_scholarships(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Danh sách học bổng."""
    q = db.query(Scholarship).filter(Scholarship.is_active == True)

    if search:
        q = q.filter(
            or_(
                Scholarship.title.ilike(f"%{search}%"),
                Scholarship.provider.ilike(f"%{search}%"),
            )
        )
    if status:
        q = q.filter(Scholarship.status == status)
    if category:
        q = q.filter(Scholarship.category == category)

    total = q.count()
    items = q.order_by(Scholarship.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": [serialize_scholarship(s, db) for s in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/scholarships", status_code=201)
def create_scholarship(data: ScholarshipCreateSchema, db: Session = Depends(get_db)):
    """Tạo học bổng mới."""
    sc = Scholarship(**data.dict())
    db.add(sc)
    try:
        db.commit()
        db.refresh(sc)
        sync_scholarship_to_chromadb(sc)
        return serialize_scholarship(sc, db)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/scholarships/{scholarship_id}")
def update_scholarship(scholarship_id: str, data: ScholarshipUpdateSchema, db: Session = Depends(get_db)):
    try:
        sid = uuid.UUID(scholarship_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ID")
    sc = db.query(Scholarship).filter(Scholarship.id == sid).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Không tìm thấy học bổng")

    for key, value in data.dict(exclude_unset=True).items():
        setattr(sc, key, value)
    try:
        db.commit()
        db.refresh(sc)
        sync_scholarship_to_chromadb(sc)
        return serialize_scholarship(sc, db)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/scholarships/{scholarship_id}")
def delete_scholarship(scholarship_id: str, db: Session = Depends(get_db)):
    try:
        sid = uuid.UUID(scholarship_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ID")
    sc = db.query(Scholarship).filter(Scholarship.id == sid).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Không tìm thấy học bổng")

    delete_scholarship_from_chromadb(str(sc.id))
    sc.is_active = False
    db.commit()
    return {"message": f"Đã xóa học bổng: {sc.title}"}
