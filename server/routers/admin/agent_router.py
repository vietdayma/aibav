"""
Admin Agent Monitor Router
Endpoints: /admin/agents/stats, /admin/agents/logs
"""
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from server.core.database import get_db
from server.models.agents import Agent
from server.models.conversations import Conversation, Message
from server.models.analytics import UsageEvent

router = APIRouter(tags=["Admin — Agents"])

# ── GPT-4o-mini pricing (OpenAI, tháng 5/2025) ───────────────────────────────
# Input:  $0.15  / 1M tokens
# Output: $0.60  / 1M tokens
# Assume split: 40% input / 60% output (heuristic for chat agents)
GPT4O_MINI_INPUT_PER_TOKEN  = 0.15  / 1_000_000   # $0.00000015
GPT4O_MINI_OUTPUT_PER_TOKEN = 0.60  / 1_000_000   # $0.00000060
INPUT_RATIO  = 0.40
OUTPUT_RATIO = 0.60

def calc_cost(tokens: int) -> float:
    """Tính chi phí USD theo giá GPT-4o-mini của OpenAI."""
    input_cost  = tokens * INPUT_RATIO  * GPT4O_MINI_INPUT_PER_TOKEN
    output_cost = tokens * OUTPUT_RATIO * GPT4O_MINI_OUTPUT_PER_TOKEN
    return round(input_cost + output_cost, 8)


@router.get("/agents/stats")
def get_agent_stats(db: Session = Depends(get_db)):
    """Thống kê per-agent: calls, latency, tokens, cost — dùng giá OpenAI GPT-4o-mini."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    agents = db.query(Agent).all()
    result = []

    for ag in agents:
        # ── Lấy tất cả messages của agent này ────────────────────────────────
        all_msgs = (
            db.query(Message)
            .filter(Message.agent_id == ag.id, Message.role == "assistant")
            .all()
        )

        # ── Fallback: lấy qua Conversation nếu agent_id chưa được set ────────
        if not all_msgs:
            conv_ids = (
                db.query(Conversation.id)
                .filter(Conversation.agent_id == ag.id)
                .subquery()
            )
            all_msgs = (
                db.query(Message)
                .filter(
                    Message.conversation_id.in_(conv_ids),
                    Message.role == "assistant"
                )
                .all()
            )

        total_calls = len(all_msgs)

        # ── Độ trễ trung bình ────────────────────────────────────────────────
        latencies = [m.latency_ms for m in all_msgs if m.latency_ms is not None]
        avg_latency = int(sum(latencies) / len(latencies)) if latencies else 0

        # ── Hôm nay: dùng DB-level filter để tránh timezone mismatch ─────────
        # today_start đã là timezone-aware (UTC), PostgreSQL DateTime(timezone=True) so sánh chuẩn
        today_msgs = (
            db.query(Message)
            .filter(
                Message.agent_id == ag.id,
                Message.role == "assistant",
                Message.created_at >= today_start,
            )
            .all()
        )
        # Fallback: nếu agent_id chưa set trong message, query qua conversation
        if not today_msgs and all_msgs:
            conv_ids_q = (
                db.query(Conversation.id)
                .filter(Conversation.agent_id == ag.id)
                .subquery()
            )
            today_msgs = (
                db.query(Message)
                .filter(
                    Message.conversation_id.in_(conv_ids_q),
                    Message.role == "assistant",
                    Message.created_at >= today_start,
                )
                .all()
            )

        # ── Tokens & Cost theo giá OpenAI GPT-4o-mini ────────────────────────
        tokens_today = sum(m.tokens_used or 0 for m in today_msgs)
        tokens_total = sum(m.tokens_used or 0 for m in all_msgs)

        # Ưu tiên dùng cost_usd từ UsageEvent nếu có, không thì tự tính
        usage_cost_today = 0.0
        usage_events_today = (
            db.query(UsageEvent)
            .filter(
                UsageEvent.agent_id == ag.id,
                UsageEvent.created_at >= today_start,
                UsageEvent.cost_usd.isnot(None)
            )
            .all()
        )
        if usage_events_today:
            usage_cost_today = float(sum(float(e.cost_usd) for e in usage_events_today))
        else:
            usage_cost_today = calc_cost(tokens_today)

        cost_total = calc_cost(tokens_total)


        # ── Errors (latency > 10s = timeout, coi là error) ───────────────────
        errors = sum(1 for m in all_msgs if (m.latency_ms or 0) > 10000)

        # ── Chart data: 7 ngày qua theo ngày ─────────────────────────────────
        chart_data = []
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end   = day_start + timedelta(days=1)
            day_msgs  = [
                m for m in all_msgs
                if m.created_at
                and day_start <= m.created_at.replace(tzinfo=timezone.utc) < day_end
            ]
            day_tokens = sum(m.tokens_used or 0 for m in day_msgs)
            chart_data.append({
                "date": day_start.strftime("%d/%m"),
                "calls": len(day_msgs),
                "tokens": day_tokens,
                "cost": round(calc_cost(day_tokens), 6),
                "latency": int(sum(m.latency_ms or 0 for m in day_msgs) / len(day_msgs)) if day_msgs else 0,
            })

        result.append({
            "id": str(ag.id),
            "agent_code": ag.agent_code,
            "name": ag.name,
            "status": ag.status,
            "model": (ag.model_config or {}).get("model", "gpt-4o-mini"),
            "calls": total_calls,
            "success": total_calls - errors,
            "errors": errors,
            "avg_latency": avg_latency,
            "tokens_today": tokens_today,
            "tokens_total": tokens_total,
            "cost_today": round(usage_cost_today, 6),
            "cost_total": round(cost_total, 6),
            "messages_today": len(today_msgs),
            "chart_data": chart_data,  # 7-day chart
            # Giá tham chiếu để frontend hiển thị
            "pricing": {
                "model": "gpt-4o-mini",
                "input_per_1m": 0.15,
                "output_per_1m": 0.60,
                "currency": "USD"
            }
        })

    return {"agents": result, "generated_at": now.isoformat()}


@router.get("/agents/logs")
def get_agent_logs(
    agent_code: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Lấy messages gần nhất từ DB làm log entries."""
    q = (
        db.query(Message, Agent.agent_code, Agent.name)
        .outerjoin(Agent, Message.agent_id == Agent.id)
        .filter(Message.role == "assistant")
    )

    if agent_code:
        q = q.filter(Agent.agent_code == agent_code)

    rows = q.order_by(desc(Message.created_at)).limit(limit).all()

    logs = []
    for msg, a_code, a_name in rows:
        latency = msg.latency_ms or 0
        level = "error" if latency > 10000 else ("warn" if latency > 5000 else "info")
        tokens = msg.tokens_used or 0
        cost = calc_cost(tokens) if tokens else 0

        # Convert UTC → Vietnam time (UTC+7)
        if msg.created_at:
            vn_time = msg.created_at.replace(tzinfo=timezone.utc) + timedelta(hours=7)
            time_str = vn_time.strftime("%H:%M:%S")
            datetime_str = vn_time.strftime("%Y-%m-%d %H:%M:%S")
        else:
            time_str = "—"
            datetime_str = "—"

        logs.append({
            "time": time_str,
            "datetime": datetime_str,
            "level": level,
            "agent": a_name or "Unknown",
            "agent_code": a_code or "unknown",
            "message": (msg.content or "")[:200],
            "latency_ms": latency,
            "tokens": tokens,
            "cost_usd": round(cost, 8),
        })


    return {"logs": logs, "count": len(logs)}

