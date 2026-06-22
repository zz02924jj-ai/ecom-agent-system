"""
Customer Service Assistant Agent

Uses MCP Client to connect to order, knowledge, and user profile services,
then combines results with LLM to generate suggested replies, sentiment analysis,
and recommended actions.

If DEEPSEEK_API_KEY is not set, operates in rule-based fallback mode.
"""
import json
import os
import sys
import logging
from typing import Optional
from dotenv import load_dotenv

# Load .env file from project root
_dotenv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
load_dotenv(_dotenv_path)

logger = logging.getLogger(__name__)

# LLM configuration
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

_llm_client = None


def _get_llm_client():
    """Get or create LLM client (OpenAI-compatible for DeepSeek API)."""
    global _llm_client
    if _llm_client is None and DEEPSEEK_API_KEY:
        try:
            from openai import OpenAI
            _llm_client = OpenAI(
                api_key=DEEPSEEK_API_KEY,
                base_url=DEEPSEEK_BASE_URL,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize LLM client: {e}")
    return _llm_client


class MCPClientSession:
    """Simple session to connect to an MCP server via stdio."""

    def __init__(self, server_script_path: str):
        self.server_script_path = server_script_path
        self.session = None
        self.read_stream = None
        self.write_stream = None

    async def __aenter__(self):
        from mcp import StdioServerParameters
        from mcp.client.stdio import stdio_client
        from mcp.client.session import ClientSession
        import sys as _sys

        server_params = StdioServerParameters(
            command=_sys.executable,
            args=[self.server_script_path],
        )
        self.stdio_ctx = stdio_client(server_params)
        self.read_stream, self.write_stream = await self.stdio_ctx.__aenter__()
        self.session = ClientSession(self.read_stream, self.write_stream)
        await self.session.__aenter__()
        await self.session.initialize()
        return self.session

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.__aexit__(exc_type, exc_val, exc_tb)
        if self.stdio_ctx:
            await self.stdio_ctx.__aexit__(exc_type, exc_val, exc_tb)


class CustomerAssistAgent:
    """Agent for customer service assistance."""

    def __init__(self):
        backend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "mcp_servers")
        self.order_server = os.path.join(backend_dir, "order_server.py")
        self.knowledge_server = os.path.join(backend_dir, "knowledge_server.py")
        self.profile_server = os.path.join(backend_dir, "user_profile_server.py")

    async def process(
        self,
        session_id: str,
        customer_message: str,
        customer_id: Optional[str] = None,
        order_id: Optional[str] = None,
    ) -> dict:
        """
        Process a customer service request and generate assistance.

        Returns:
            dict with suggested_reply, sentiment, suggested_actions, matched_faqs, order_info, conversation_history
        """
        # Collect data from MCP servers
        order_info = None
        faq_results = []
        conversation_history = []
        customer_profile = None

        # 1. Query order info if order_id provided
        if order_id:
            order_info = await self._call_mcp(
                self.order_server, "query_order", {"order_id": order_id}
            )

        # 2. Get conversation history
        convs = await self._call_mcp(
            self.profile_server, "get_session_conversations", {"session_id": session_id}
        )
        if convs and "messages" in convs:
            conversation_history = convs["messages"]

        # 3. Search knowledge base for FAQ
        faq_result = await self._call_mcp(
            self.knowledge_server, "search_faq", {"query": customer_message, "top_k": 3}
        )
        if faq_result and "results" in faq_result:
            faq_results = faq_result["results"]

        # 4. Get customer profile if customer_id
        if customer_id:
            profile = await self._call_mcp(
                self.profile_server, "get_customer_profile", {"customer_id": customer_id}
            )
            if profile:
                customer_profile = profile

        # 5. Generate reply using LLM or fallback
        llm_client = _get_llm_client()
        if llm_client:
            result = self._generate_with_llm(
                llm_client, customer_message, order_info, faq_results,
                conversation_history, customer_profile
            )
        else:
            result = self._generate_fallback(
                customer_message, order_info, faq_results, conversation_history
            )

        result.update({
            "session_id": session_id,
            "order_info": order_info,
            "matched_faqs": faq_results,
            "conversation_history": conversation_history,
        })
        return result

    async def _call_mcp(self, server_path: str, tool_name: str, arguments: dict) -> Optional[dict]:
        """Call an MCP server tool and return parsed result."""
        try:
            async with MCPClientSession(server_path) as session:
                result = await session.call_tool(tool_name, arguments)
                if result.content and len(result.content) > 0:
                    return json.loads(result.content[0].text)
        except Exception as e:
            logger.error(f"MCP call failed: {server_path}/{tool_name}: {e}")
        return None

    def _generate_with_llm(
        self, client, message: str, order_info, faqs, history, profile
    ) -> dict:
        """Generate response using LLM."""
        # Build context
        context_parts = [{"role": "system", "content": """你是一个电商客服辅助AI。严格按照以下JSON格式输出，不要加markdown标记：

{
  "suggested_reply": "建议回复内容（中文）",
  "sentiment": {
    "overall_score": -0.5,
    "trend": "stable|improving|deteriorating",
    "customer_urgency": "low|medium|high"
  },
  "suggested_actions": [
    {
      "action_type": "exchange|return|shipping|refund|other",
      "description": "操作描述",
      "priority": 1
    }
  ]
}

要求：
- overall_score 必须在 -1 到 1 之间（小数）
- trend 只能是 improving/stable/deteriorating
- customer_urgency 只能是 low/medium/high
- action_type 只能是 exchange/return/shipping/refund/other
- priority 必须是整数 1-5（1最高优先级）
- 请确保JSON是有效的
"""}]

        # Add conversation history (last 4 messages for context)
        if history:
            for msg in history[-4:]:
                context_parts.append({
                    "role": "user" if msg.get("user_message") else "assistant",
                    "content": msg.get("user_message") or msg.get("agent_reply", "")
                })

        # Add order info
        if order_info and isinstance(order_info, dict) and "order_id" in order_info:
            context_parts.append({
                "role": "user",
                "content": f"【订单信息】订单号:{order_info.get('order_id')} 商品:{order_info.get('product_name')} 状态:{order_info.get('status')}"
            })

        # Add FAQ matches
        if faqs:
            faq_text = "\n".join([f"Q: {f['question']}\nA: {f['answer']}" for f in faqs[:2]])
            context_parts.append({
                "role": "user",
                "content": f"【相关知识库】\n{faq_text}"
            })

        # Current customer message
        context_parts.append({
            "role": "user",
            "content": f"【客户最新消息】{message}\n\n请基于以上上下文生成回复和分析（JSON格式）。"
        })

        try:
            response = client.chat.completions.create(
                model=LLM_MODEL,
                messages=context_parts,
                temperature=0.3,
                max_tokens=2000,
            )
            content = response.choices[0].message.content
            # Try to extract JSON from response
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()
            else:
                json_str = content.strip()
            parsed = json.loads(json_str)
            return {
                "suggested_reply": parsed.get("suggested_reply", content[:500]),
                "sentiment": parsed.get("sentiment", {
                    "overall_score": 0, "trend": "stable", "customer_urgency": "medium"
                }),
                "suggested_actions": parsed.get("suggested_actions", []),
            }
        except Exception as e:
            logger.warning(f"LLM generation failed, using fallback: {e}")
            return self._generate_fallback(message, order_info, faqs, history)

    def _generate_fallback(self, message: str, order_info, faqs, history) -> dict:
        """Rule-based fallback when LLM is not available."""
        message_lower = message.lower()

        # Sentiment detection (simple keyword-based)
        negative_words = ["坏", "差", "问题", "退货", "退款", "投诉", "不", "坏点", "异响", "断连", "漂移"]
        positive_words = ["好", "感谢", "可以", "行", "谢谢", "满意"]

        neg_score = sum(1 for w in negative_words if w in message) / max(len(message), 1)
        pos_score = sum(1 for w in positive_words if w in message) / max(len(message), 1)
        sentiment_score = max(-1, min(1, pos_score * 5 - neg_score * 3))

        urgency = "low"
        if any(w in message for w in ["急", "投诉", "马上", "立刻", "坏点", "异响"]):
            urgency = "high"
        elif any(w in message for w in ["问题", "退货", "退款", "不"]):
            urgency = "medium"

        # Generate suggested reply
        if "坏点" in message or "坏" in message:
            reply = "非常抱歉给您带来不便。您反馈的问题我们非常重视，请您提供订单号，我来为您查询退换货流程。"
            actions = [{"action_type": "exchange", "description": "发起换货申请", "priority": 1}]
        elif "退货" in message or "退款" in message:
            reply = "好的，我来为您办理退货退款。请问您的订单号和退货原因是什么？"
            actions = [{"action_type": "return", "description": "发起退货退款", "priority": 2}]
        elif "物流" in message or "快递" in message or "到" in message:
            reply = "我来为您查询物流信息，请稍等。请提供您的订单号。"
            actions = [{"action_type": "shipping", "description": "查询物流信息", "priority": 3}]
        elif faqs:
            best_faq = faqs[0]
            reply = f"关于您的问题，我为您找到了相关解答：{best_faq['answer']}\n\n如果还有其他疑问，请随时告诉我。"
            actions = [{"action_type": "other", "description": f"FAQ推荐: {best_faq['question']}", "priority": 4}]
        else:
            reply = "您好，感谢您的咨询。我已收到您的消息，正在为您查询相关信息，请稍等。请问您能提供更多细节或订单号吗？"
            actions = [{"action_type": "other", "description": "询问更多信息", "priority": 5}]

        return {
            "suggested_reply": reply,
            "sentiment": {
                "overall_score": round(sentiment_score, 2),
                "trend": "deteriorating" if sentiment_score < -0.3 else "improving" if sentiment_score > 0.3 else "stable",
                "customer_urgency": urgency,
            },
            "suggested_actions": actions,
        }
