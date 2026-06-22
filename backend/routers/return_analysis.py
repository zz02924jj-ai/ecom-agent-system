"""
Return Analysis API Router

Handles return analysis requests.
Main Agent identifies the intent and routes to ReturnAnalysisAgent.
"""
import logging
from fastapi import APIRouter, HTTPException, Query

from models.schemas import ReturnAnalysisRequest, ReturnAnalysisResponse
from models.schemas import ReturnClusteringResult, AnomalyItem, TrendItem
from agents.return_analysis_agent import ReturnAnalysisAgent

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/return-analysis", tags=["Return Analysis"])

_agent: ReturnAnalysisAgent | None = None


def get_agent() -> ReturnAnalysisAgent:
    global _agent
    if _agent is None:
        _agent = ReturnAnalysisAgent()
    return _agent


@router.post("", response_model=ReturnAnalysisResponse)
async def return_analysis(request: ReturnAnalysisRequest):
    """
    Perform return analysis including clustering, anomaly detection, and trends.

    The main agent routes to ReturnAnalysisAgent for processing.
    """
    try:
        agent = get_agent()
        result = await agent.analyze(
            start_date=request.start_date,
            end_date=request.end_date,
            group_by=request.group_by or "category",
        )

        # Parse clustering results
        clusters = [
            ReturnClusteringResult(
                cluster_name=c.get("cluster_name", ""),
                count=c.get("count", 0),
                percentage=c.get("percentage", 0.0),
                top_reasons=c.get("top_reasons", []),
                avg_refund_amount=c.get("avg_refund_amount", 0.0),
            )
            for c in result.get("clustering", [])
        ]

        # Parse anomalies
        anomalies = [
            AnomalyItem(
                return_id=a.get("return_id", ""),
                order_id=a.get("order_id", ""),
                reason_text=a.get("reason_text", ""),
                anomaly_type=a.get("anomaly_type", ""),
                severity=a.get("severity", "low"),
                description=a.get("description", ""),
            )
            for a in result.get("anomalies", [])
        ]

        # Parse trends
        trends = [
            TrendItem(
                date=t.get("date", ""),
                return_count=t.get("return_count", 0),
                total_refund_amount=t.get("total_refund_amount", 0.0),
                top_category=t.get("top_category", ""),
            )
            for t in result.get("trends", [])
        ]

        return ReturnAnalysisResponse(
            total_returns=result.get("total_returns", 0),
            total_refund_amount=result.get("total_refund_amount", 0.0),
            clustering=clusters,
            anomalies=anomalies,
            trends=trends,
        )

    except Exception as e:
        logger.error(f"Return analysis error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary")
async def get_return_summary(
    start_date: str = Query("2024-06-01", description="开始日期"),
    end_date: str = Query("2024-07-31", description="结束日期"),
):
    """
    Quick summary of return data (for dashboard display).
    """
    try:
        from utils.db import get_returns_by_date_range
        records = get_returns_by_date_range(start_date, end_date)

        approved = sum(1 for r in records if r.get("is_approved", "").lower() == "true")
        total_refund = sum(float(r.get("refund_amount", 0)) for r in records)

        return {
            "total_returns": len(records),
            "approved_returns": approved,
            "rejected_returns": len(records) - approved,
            "total_refund_amount": round(total_refund, 2),
            "approval_rate": round(approved / len(records) * 100, 1) if records else 0,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
