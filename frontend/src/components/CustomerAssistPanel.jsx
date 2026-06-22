import React, { useState } from 'react';
import {
  Card, Input, Button, Tag, List, Typography, Space,
  Descriptions, Divider, Alert, Spin, Segmented,
} from 'antd';
import {
  SendOutlined, SoundOutlined, OrderedListOutlined,
  QuestionCircleOutlined, SmileOutlined, FrownOutlined,
  MehOutlined, ThunderboltOutlined,
} from '@ant-design/icons';
import { customerAssist } from '../api';

const { Text, Title, Paragraph } = Typography;
const { TextArea } = Input;

export default function CustomerAssistPanel() {
  const [sessionId, setSessionId] = useState('SESS001');
  const [customerId, setCustomerId] = useState('CUS004');
  const [orderId, setOrderId] = useState('ORD20240601004');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleSubmit = async () => {
    if (!message.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await customerAssist({
        session_id: sessionId,
        customer_message: message,
        customer_id: customerId || undefined,
        order_id: orderId || undefined,
      });
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const getSentimentIcon = (score) => {
    if (score < -0.3) return <FrownOutlined style={{ color: '#ff4d4f', fontSize: 24 }} />;
    if (score > 0.3) return <SmileOutlined style={{ color: '#52c41a', fontSize: 24 }} />;
    return <MehOutlined style={{ color: '#faad14', fontSize: 24 }} />;
  };

  const getSentimentColor = (score) => {
    if (score < -0.3) return 'red';
    if (score > 0.3) return 'green';
    return 'orange';
  };

  const getUrgencyColor = (urgency) => {
    const map = { high: 'red', medium: 'orange', low: 'green' };
    return map[urgency] || 'default';
  };

  const getActionColor = (priority) => {
    if (priority <= 2) return 'red';
    if (priority <= 3) return 'orange';
    return 'blue';
  };

  return (
    <div style={{ display: 'flex', gap: 16, height: '100%' }}>
      {/* Left: Conversation input area */}
      <Card
        title={<Space><SoundOutlined /> 客服会话</Space>}
        style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
        styles={{ body: { flex: 1, display: 'flex', flexDirection: 'column' } }}
      >
        <Space direction="vertical" style={{ width: '100%' }} size="small">
          <Input
            addonBefore="会话ID"
            value={sessionId}
            onChange={(e) => setSessionId(e.target.value)}
            placeholder="SESS001"
            size="small"
          />
          <Space>
            <Input
              addonBefore="客户ID"
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              placeholder="CUS004"
              size="small"
              style={{ width: 200 }}
            />
            <Input
              addonBefore="订单号"
              value={orderId}
              onChange={(e) => setOrderId(e.target.value)}
              placeholder="可选"
              size="small"
              style={{ width: 220 }}
            />
          </Space>
        </Space>

        <Divider style={{ margin: '12px 0' }} />

        {/* Conversation history display */}
        {result?.conversation_history?.length > 0 && (
          <div style={{ flex: 1, overflow: 'auto', marginBottom: 12, maxHeight: 300 }}>
            <List
              size="small"
              dataSource={result.conversation_history}
              renderItem={(msg, idx) => (
                <List.Item style={{ padding: '4px 0' }}>
                  <div style={{ width: '100%' }}>
                    <Space>
                      <Tag color="blue">客户</Tag>
                      <Text type="secondary" style={{ fontSize: 12 }}>{msg.timestamp}</Text>
                    </Space>
                    <Paragraph style={{ margin: '2px 0 0 16px', fontSize: 13 }}>{msg.user_message}</Paragraph>
                    {msg.agent_reply && (
                      <>
                        <Space>
                          <Tag color="green">客服</Tag>
                        </Space>
                        <Paragraph style={{ margin: '0 0 0 16px', fontSize: 13, color: '#666' }}>
                          {msg.agent_reply}
                        </Paragraph>
                      </>
                    )}
                  </div>
                </List.Item>
              )}
            />
          </div>
        )}

        <div style={{ marginTop: 'auto' }}>
          <TextArea
            rows={3}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="输入客户最新消息..."
          />
          <Button
            type="primary"
            icon={<SendOutlined />}
            onClick={handleSubmit}
            loading={loading}
            style={{ marginTop: 8 }}
            block
          >
            生成建议回复
          </Button>
        </div>
      </Card>

      {/* Right: Analysis result */}
      <Card
        title={<Space><OrderedListOutlined /> AI 辅助建议</Space>}
        style={{ flex: 1 }}
        loading={loading}
      >
        {error && <Alert message={error} type="error" showIcon closable />}

        {!result && !loading && (
          <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
            <SoundOutlined style={{ fontSize: 48, marginBottom: 16 }} />
            <Text>输入客户消息并点击"生成建议回复"</Text>
          </div>
        )}

        {result && (
          <>
            {/* Sentiment */}
            <Card size="small" title="情绪分析" style={{ marginBottom: 12 }}>
              <Space direction="vertical" style={{ width: '100%' }}>
                <Space>
                  {getSentimentIcon(result.sentiment.overall_score)}
                  <Text strong>
                    情绪得分: {result.sentiment.overall_score.toFixed(2)}
                  </Text>
                  <Tag color={getSentimentColor(result.sentiment.overall_score)}>
                    {result.sentiment.trend === 'improving' ? '好转中' :
                     result.sentiment.trend === 'deteriorating' ? '恶化中' : '稳定'}
                  </Tag>
                </Space>
                <Space>
                  <ThunderboltOutlined />
                  <Text>紧急程度: </Text>
                  <Tag color={getUrgencyColor(result.sentiment.customer_urgency)}>
                    {result.sentiment.customer_urgency === 'high' ? '高' :
                     result.sentiment.customer_urgency === 'medium' ? '中' : '低'}
                  </Tag>
                </Space>
              </Space>
            </Card>

            {/* Suggested reply */}
            <Card size="small" title="建议回复" style={{ marginBottom: 12 }}>
              <Paragraph
                style={{
                  background: '#f6ffed', padding: 12, borderRadius: 6,
                  border: '1px solid #b7eb8f',
                }}
              >
                {result.suggested_reply}
              </Paragraph>
            </Card>

            {/* Suggested actions */}
            {result.suggested_actions?.length > 0 && (
              <Card size="small" title="推荐操作" style={{ marginBottom: 12 }}>
                <Space wrap>
                  {result.suggested_actions.map((action, idx) => (
                    <Tag
                      key={idx}
                      color={getActionColor(action.priority)}
                      style={{ padding: '2px 8px', fontSize: 13 }}
                    >
                      {action.description}
                    </Tag>
                  ))}
                </Space>
              </Card>
            )}

            {/* Order info */}
            {result.order_info && (
              <Card size="small" title="关联订单" style={{ marginBottom: 12 }}>
                <Descriptions size="small" column={2}>
                  <Descriptions.Item label="订单号">{result.order_info.order_id}</Descriptions.Item>
                  <Descriptions.Item label="状态">{result.order_info.status}</Descriptions.Item>
                  <Descriptions.Item label="商品">{result.order_info.product_name}</Descriptions.Item>
                  <Descriptions.Item label="金额">¥{result.order_info.total_amount}</Descriptions.Item>
                </Descriptions>
              </Card>
            )}

            {/* FAQ matches */}
            {result.matched_faqs?.length > 0 && (
              <Card size="small" title={<Space><QuestionCircleOutlined /> 匹配知识库</Space>}>
                <List
                  size="small"
                  dataSource={result.matched_faqs}
                  renderItem={(faq) => (
                    <List.Item>
                      <div>
                        <Text strong>{faq.question}</Text>
                        <Paragraph style={{ margin: 0, fontSize: 12, color: '#666' }}>
                          {faq.answer.slice(0, 100)}...
                        </Paragraph>
                        <Tag color="purple">{faq.category}</Tag>
                      </div>
                    </List.Item>
                  )}
                />
              </Card>
            )}
          </>
        )}
      </Card>
    </div>
  );
}
