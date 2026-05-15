"""
Admin Overview & Service Health Router
Endpoints: /admin/overview, /admin/overview/service-health
"""
import time
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from server.core.database import get_db
from server.models.users import User
from server.models.agents import Agent
from server.models.conversations import Conversation, Message

router = APIRouter(tags=["Admin — Overview"])


@router.get("/overview")
def get_overview(db: Session = Depends(get_db)):
    """Dashboard KPIs: users, conversations, messages, agent distribution."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    students = db.query(User).filter(User.role == "student").count()
    admins = db.query(User).filter(User.role == "admin").count()

    total_conversations = db.query(Conversation).count()
    total_messages = db.query(Message).count()

    today_messages = (
        db.query(Message)
        .filter(Message.created_at >= today_start)
        .count()
    )

    agent_dist_rows = (
        db.query(Agent.agent_code, Agent.name, func.count(Conversation.id).label("conv_count"))
        .outerjoin(Conversation, Conversation.agent_id == Agent.id)
        .group_by(Agent.agent_code, Agent.name)
        .all()
    )

    total_convs_for_pct = sum(r.conv_count for r in agent_dist_rows) or 1
    agent_distribution = [
        {
            "agent_code": r.agent_code,
            "name": r.name,
            "conversations": r.conv_count,
            "percentage": round(r.conv_count / total_convs_for_pct * 100, 1),
        }
        for r in agent_dist_rows
    ]

    weekly_trend = []
    for i in range(6, -1, -1):
        day = today_start - timedelta(days=i)
        count = (
            db.query(Message)
            .filter(
                Message.created_at >= day,
                Message.created_at < day + timedelta(days=1),
            )
            .count()
        )
        weekly_trend.append({"date": day.strftime("%Y-%m-%d"), "messages": count})

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "students": students,
            "admins": admins,
        },
        "conversations": {
            "total": total_conversations,
            "messages_total": total_messages,
            "messages_today": today_messages,
        },
        "agent_distribution": agent_distribution,
        "weekly_trend": weekly_trend,
    }


@router.get("/overview/service-health")
def get_service_health(db: Session = Depends(get_db)):
    """Kiểm tra health các dịch vụ: PostgreSQL, ChromaDB, MinIO."""
    services = []

    # PostgreSQL ping
    try:
        from sqlalchemy import text
        t0 = time.monotonic()
        db.execute(text("SELECT 1"))
        pg_latency = int((time.monotonic() - t0) * 1000)
        services.append({"name": "PostgreSQL", "status": "online", "latency_ms": pg_latency})
    except Exception as e:
        services.append({"name": "PostgreSQL", "status": "down", "latency_ms": None, "error": str(e)})

    # ChromaDB ping
    try:
        import httpx
        t0 = time.monotonic()
        resp = httpx.get("http://hvnh_chroma:8000/api/v1/heartbeat", timeout=2)
        chroma_latency = int((time.monotonic() - t0) * 1000)
        services.append({
            "name": "ChromaDB",
            "status": "online" if resp.status_code == 200 else "warning",
            "latency_ms": chroma_latency,
        })
    except Exception:
        services.append({"name": "ChromaDB", "status": "warning", "latency_ms": None})

    # MinIO ping
    try:
        import httpx
        t0 = time.monotonic()
        resp = httpx.get("http://minio:9000/minio/health/live", timeout=2)
        minio_latency = int((time.monotonic() - t0) * 1000)
        services.append({
            "name": "MinIO",
            "status": "online" if resp.status_code == 200 else "warning",
            "latency_ms": minio_latency,
        })
    except Exception:
        services.append({"name": "MinIO", "status": "warning", "latency_ms": None})

    return {"services": services, "checked_at": datetime.now(timezone.utc).isoformat()}


@router.get("/pipeline/health")
def get_pipeline_health(db: Session = Depends(get_db)):
    """Kiểm tra health chi tiết của data pipeline"""
    result = {"chromadb": {}, "minio": "unknown", "postgres": "unknown"}
    
    # 1. PostgreSQL
    try:
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        result["postgres"] = "ok"
    except Exception as e:
        result["postgres"] = str(e)
        
    # 2. MinIO
    try:
        from server.core.minio_client import minio_client
        if minio_client.client.bucket_exists("hvnh-documents"):
             result["minio"] = "ok"
        else:
             result["minio"] = "missing bucket: hvnh-documents"
    except Exception as e:
        result["minio"] = str(e)
        
    # 3. ChromaDB
    try:
        from server.services.embedding_engine import get_chroma_client
        from server.services.data_pipeline import COLLECTION_REGISTRY
        client = get_chroma_client()
        for col_name in COLLECTION_REGISTRY.keys():
            try:
                col = client.get_collection(col_name)
                result["chromadb"][col_name] = col.count()
            except Exception:
                # Collection might not exist yet, default to 0
                result["chromadb"][col_name] = 0
    except Exception as e:
        result["chromadb"] = {"error": str(e)}

    return result
