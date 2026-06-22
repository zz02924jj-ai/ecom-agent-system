"""Pydantic data models for request/response schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ===== Customer Assist Schemas =====

class CustomerAssistRequest(BaseModel):
    """客服辅助请求"""
    session_id: str = Field(..., description="客服会话ID")
    customer_message: str = Field(..., description="客户最新消息")
    customer_id: Optional[str] = Field(None, description="客户ID")
    order_id: Optional[str] = Field(None, description="关联订单号")


class FAQItem(BaseModel):
    """FAQ匹配项"""
    id: str
    question: str
    answer: str
    category: str
    match_score: float


class OrderInfo(BaseModel):
    """订单信息"""
    order_id: str
    customer_name: str
    status: str
    total_amount: float
    created_at: str
    product_name: str
    product_sku: str
    tracking_number: Optional[str] = None


class ConversationMessage(BaseModel):
    """对话消息"""
    timestamp: str
    user_message: str
    agent_reply: Optional[str] = None
    sentiment: str


class SuggestedAction(BaseModel):
    """建议动作"""
    action_type: str = Field(..., description="动作类型: exchange/return/shipping/refund/other")
    description: str = Field(..., description="动作描述")
    priority: int = Field(..., description="优先级 1-5")


class SentimentResult(BaseModel):
    """情绪分析结果"""
    overall_score: float = Field(..., description="总体情绪得分 -1~1")
    trend: str = Field(..., description="情绪趋势 improving/stable/deteriorating")
    customer_urgency: str = Field(..., description="紧急程度 low/medium/high")


class CustomerAssistResponse(BaseModel):
    """客服辅助响应"""
    session_id: str
    suggested_reply: str = Field(..., description="建议回复内容")
    sentiment: SentimentResult
    suggested_actions: list[SuggestedAction]
    matched_faqs: list[FAQItem] = []
    order_info: Optional[OrderInfo] = None
    conversation_history: list[ConversationMessage] = []


# ===== Return Analysis Schemas =====

class ReturnAnalysisRequest(BaseModel):
    """退货分析请求"""
    start_date: str = Field(..., description="开始日期 YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期 YYYY-MM-DD")
    group_by: Optional[str] = Field("category", description="分组方式: category/product_sku")


class ReturnClusteringResult(BaseModel):
    """退货聚类结果"""
    cluster_name: str
    count: int
    percentage: float
    top_reasons: list[str]
    avg_refund_amount: float


class AnomalyItem(BaseModel):
    """异常检测项"""
    return_id: str
    order_id: str
    reason_text: str
    anomaly_type: str  # high_refund / repeated_return / suspicious_pattern
    severity: str  # low / medium / high
    description: str


class TrendItem(BaseModel):
    """趋势数据点"""
    date: str
    return_count: int
    total_refund_amount: float
    top_category: str


class ReturnAnalysisResponse(BaseModel):
    """退货分析响应"""
    total_returns: int
    total_refund_amount: float
    clustering: list[ReturnClusteringResult]
    anomalies: list[AnomalyItem]
    trends: list[TrendItem]


# ===== Natural Query Schemas =====

class NaturalQueryRequest(BaseModel):
    """自然语言查询请求"""
    query: str = Field(..., description="用户自然语言查询")
    context: Optional[dict] = Field(None, description="上下文信息")


class NaturalQueryResponse(BaseModel):
    """自然语言查询响应"""
    original_query: str
    interpreted_intent: str
    query_type: str  # order / return / customer_service / mixed
    result: dict
    visualization_data: Optional[dict] = None


# ===== Health Check =====

class HealthResponse(BaseModel):
    status: str
    version: str
    services: dict[str, str]
