"""
Customer Assist API Router

Handles customer service assistance requests.
Main Agent identifies the intent and routes to CustomerAssistAgent.
"""
import json
import logging
from fastapi import APIRouter, HTTPException

from models.schemas import CustomerAssistRequest, CustomerAssistResponse
from models.schemas import SentimentResult, SuggestedAction, OrderInfo, ConversationMessage, FAQItem
from agents.customer_assist_agent import CustomerAssistAgent

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/customer-assist", tags=["Customer Assist"])

# Singleton agent instance
_agent: CustomerAssistAgent | None = None


def get_agent() -> CustomerAssistAgent:
    global _agent
    if _agent is None:
        _agent = CustomerAssistAgent()
    return _agent


@router.post("", response_model=CustomerAssistResponse)
async def customer_assist(request: CustomerAssistRequest):
    """
    Generate customer service assistance suggestions.

    The main agent identifies the request type and routes to
    the CustomerAssistAgent for processing.
    """
    try:
        agent = get_agent()
        result = await agent.process(
            session_id=request.session_id,
            customer_message=request.customer_message,
            customer_id=request.customer_id,
            order_id=request.order_id,
        )

        # Parse order_info
        order_info = None
        if result.get("order_info") and isinstance(result["order_info"], dict):
            oi = result["order_info"]
            if "order_id" in oi:
                order_info = OrderInfo(
                    order_id=oi.get("order_id", ""),
                    customer_name=oi.get("customer_name", ""),
                    status=oi.get("status", ""),
                    total_amount=float(oi.get("total_amount", 0)),
                    created_at=oi.get("created_at", ""),
                    product_name=oi.get("product_name", ""),
                    product_sku=oi.get("product_sku", ""),
                    tracking_number=oi.get("tracking_number"),
                )

        # Parse sentiment (sanitize LLM output)
        sentiment_data = result.get("sentiment", {})
        raw_score = sentiment_data.get("overall_score", 0)
        try:
            score = max(-1.0, min(1.0, float(raw_score)))
        except (ValueError, TypeError):
            score = 0.0
        valid_trends = ["improving", "stable", "deteriorating"]
        trend = sentiment_data.get("trend", "stable")
        if trend not in valid_trends:
            trend = "stable"
        valid_urgencies = ["low", "medium", "high"]
        urgency = sentiment_data.get("customer_urgency", "medium")
        if urgency not in valid_urgencies:
            urgency = "medium"
        sentiment = SentimentResult(
            overall_score=score,
            trend=trend,
            customer_urgency=urgency,
        )

        # Parse suggested actions (sanitize LLM output)
        valid_action_types = ["exchange", "return", "shipping", "refund", "other"]
        actions = []
        for a in result.get("suggested_actions", []):
            try:
                at = a.get("action_type", "other")
                if at not in valid_action_types:
                    at = "other"
                raw_p = a.get("priority", 5)
                p = max(1, min(5, int(raw_p)))
            except (ValueError, TypeError):
                p = 5
            actions.append(SuggestedAction(
                action_type=at,
                description=a.get("description", ""),
                priority=p,
            ))

        # Parse FAQs
        faqs = [
            FAQItem(
                id=f.get("id", ""),
                question=f.get("question", ""),
                answer=f.get("answer", ""),
                category=f.get("category", ""),
                match_score=f.get("match_score", 0.0),
            )
            for f in result.get("matched_faqs", [])
        ]

        # Parse conversation history
        history = [
            ConversationMessage(
                timestamp=msg.get("timestamp", ""),
                user_message=msg.get("user_message", ""),
                agent_reply=msg.get("agent_reply"),
                sentiment=msg.get("sentiment", ""),
            )
            for msg in result.get("conversation_history", [])
        ]

        return CustomerAssistResponse(
            session_id=result.get("session_id", request.session_id),
            suggested_reply=result.get("suggested_reply", ""),
            sentiment=sentiment,
            suggested_actions=actions,
            matched_faqs=faqs,
            order_info=order_info,
            conversation_history=history,
        )

    except Exception as e:
        logger.error(f"Customer assist error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}")
async def get_session_history(session_id: str):
    """
    Get conversation history for a session.
    """
    try:
        from utils.db import get_conversation_by_session
        convs = get_conversation_by_session(session_id)
        return {"session_id": session_id, "messages": convs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
