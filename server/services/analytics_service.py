import uuid
from decimal import Decimal
from sqlalchemy.orm import Session
from server.models.analytics import UsageEvent
from server.core.logging_config import setup_logger

logger = setup_logger("service.analytics")

# Giá token tham khảo (USD / 1k tokens) - Có thể đưa vào config sau
MODEL_PRICING = {
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "default": {"input": 0.001, "output": 0.002}
}

def record_usage(
    db: Session,
    user_id: uuid.UUID | None,
    agent_id: uuid.UUID | None,
    conversation_id: uuid.UUID | None,
    event_type: str,
    tokens_used: int,
    latency_ms: int = 0,
    model_name: str = "gpt-4o-mini"
):
    """Ghi lại lịch sử sử dụng Token và chi phí vào Database."""
    try:
        # Tính toán chi phí ước tính
        pricing = MODEL_PRICING.get(model_name, MODEL_PRICING["default"])
        # Giả định 70% input, 30% output nếu không có split cụ thể
        input_tokens = tokens_used * 0.7
        output_tokens = tokens_used * 0.3
        
        cost = (input_tokens / 1000 * pricing["input"]) + (output_tokens / 1000 * pricing["output"])
        
        event = UsageEvent(
            user_id=user_id,
            agent_id=agent_id,
            conversation_id=conversation_id,
            event_type=event_type,
            tokens_used=tokens_used,
            latency_ms=latency_ms,
            cost_usd=Decimal(str(round(cost, 6))),
            device_type="web"
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        logger.info(f"Recorded usage: {tokens_used} tokens, cost: ${cost:.6f}")
        return event
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording usage: {e}")
        return None
