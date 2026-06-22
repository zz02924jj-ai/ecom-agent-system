import React, { useState } from 'react';
import {
  Card, Input, Button, Typography, Space, Tag, Alert,
  Spin, Descriptions, Table, Collapse, Divider, Row, Col, Statistic,
} from 'antd';
import {
  SendOutlined, BulbOutlined, BranchesOutlined,
  CodeOutlined,
} from '@ant-design/icons';
import { naturalQuery } from '../api';

const { Text, Title, Paragraph } = Typography;
const { TextArea } = Input;

const suggestQueries = [
  '查询订单ORD20240601001',
  '最近一个月的退货分析',
  '查看客户CUS001的订单',
  '最近的客服会话情况',
  '退货异常检测',
];

export default function NaturalQuery() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleSubmit = async (q) => {
    const queryText = q || query;
    if (!queryText.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await naturalQuery(queryText, {});
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const intentLabels = {
    order_query: { text: '订单查询', color: 'blue' },
    return_analysis: { text: '退货分析', color: 'red' },
    customer_service: { text: '客服会话', color: 'green' },
    general: { text: '综合', color: 'purple' },
    mixed: { text: '混合查询', color: 'orange' },
  };

  return (
    <div>
      <Card>
        <Space direction="vertical" style={{ width: '100%' }} size="middle">
          <div>
            <Title level={5}><BulbOutlined /> 自然语言查询</Title>
            <Text type="secondary">
              输入自然语言查询，主Agent会自动识别意图并路由到对应的子Agent处理
            </Text>
          </div>

          <TextArea
            rows={3}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="例：查询最近的退货分析情况"
            onPressEnter={(e) => {
              if (!e.shiftKey) { e.preventDefault(); handleSubmit(); }
            }}
          />
          <Button
            type="primary"
            icon={<SendOutlined />}
            onClick={() => handleSubmit()}
            loading={loading}
            size="large"
          >
            查询
          </Button>

          {/* Suggested queries */}
          <div>
            <Text type="secondary" style={{ fontSize: 12 }}>试试这些查询：</Text>
            <div style={{ marginTop: 4 }}>
              <Space wrap>
                {suggestQueries.map((q) => (
                  <Tag
                    key={q}
                    style={{ cursor: 'pointer', padding: '2px 8px' }}
                    onClick={() => { setQuery(q); handleSubmit(q); }}
                    color="geekblue"
                  >
                    {q}
                  </Tag>
                ))}
              </Space>
            </div>
          </div>
        </Space>
      </Card>

      {/* Results */}
      <div style={{ marginTop: 16 }}>
        {error && <Alert message={error} type="error" showIcon closable style={{ marginBottom: 16 }} />}

        {loading && (
          <div style={{ textAlign: 'center', padding: 40 }}>
            <Spin size="large" />
            <br />
            <Text type="secondary">正在分析查询...</Text>
          </div>
        )}

        {result && !loading && (
          <Card
            title={
              <Space>
                <BranchesOutlined />
                查询结果
                <Tag color={(intentLabels[result.interpreted_intent] || intentLabels.general).color}>
                  {(intentLabels[result.interpreted_intent] || intentLabels.general).text}
                </Tag>
              </Space>
            }
          >
            <Descriptions column={1} size="small">
              <Descriptions.Item label="原始查询">{result.original_query}</Descriptions.Item>
              <Descriptions.Item label="识别意图">{result.interpreted_intent}</Descriptions.Item>
              <Descriptions.Item label="查询类型">{result.query_type}</Descriptions.Item>
            </Descriptions>

            <Divider />

            {/* Order query results */}
            {result.result?.data?.orders && (
              <div>
                <Text strong>订单列表 (共 {result.result.data.total} 条)</Text>
                <Table
                  dataSource={result.result.data.orders}
                  columns={[
                    { title: '订单号', dataIndex: 'order_id', key: 'order_id' },
                    { title: '客户', dataIndex: 'customer_name', key: 'customer_name' },
                    { title: '商品', dataIndex: 'product_name', key: 'product_name', ellipsis: true },
                    { title: '金额', dataIndex: 'total_amount', key: 'total_amount', render: (v) => `¥${v}` },
                    { title: '状态', dataIndex: 'status', key: 'status', render: (s) => {
                      const colors = { delivered: 'green', shipped: 'blue', returning: 'orange', returned: 'red', cancelled: 'default' };
                      return <Tag color={colors[s] || 'default'}>{s}</Tag>;
                    }},
                  ]}
                  rowKey="order_id"
                  size="small"
                  pagination={false}
                  scroll={{ x: 600 }}
                />
              </div>
            )}

            {/* Return analysis results */}
            {result.result?.clustering && (
              <div>
                <Divider />
                <Text strong style={{ fontSize: 16 }}>退货分析结果</Text>

                {/* Summary stats */}
                <Row gutter={[16, 16]} style={{ marginTop: 12, marginBottom: 16 }}>
                  <Col span={8}>
                    <Card size="small">
                      <Statistic title="退货总数" value={result.result.total_returns || 0} suffix="单" />
                    </Card>
                  </Col>
                  <Col span={8}>
                    <Card size="small">
                      <Statistic
                        title="退款总额"
                        value={result.result.total_refund_amount || 0}
                        precision={2}
                        prefix="¥"
                      />
                    </Card>
                  </Col>
                  <Col span={8}>
                    <Card size="small">
                      <Statistic
                        title="异常数"
                        value={result.result.anomalies?.length || 0}
                        suffix="项"
                        valueStyle={{ color: (result.result.anomalies?.length || 0) > 5 ? '#cf1322' : '#3f8600' }}
                      />
                    </Card>
                  </Col>
                </Row>

                {/* Clustering table */}
                <Collapse
                  defaultActiveKey={['clustering']}
                  items={[{
                    key: 'clustering',
                    label: `聚类分析 (${result.result.clustering.length}个类别)`,
                    children: (
                      <Table
                        dataSource={result.result.clustering}
                        columns={[
                          { title: '类别', dataIndex: 'cluster_name', key: 'cluster_name' },
                          { title: '数量', dataIndex: 'count', key: 'count', sorter: (a, b) => a.count - b.count },
                          { title: '占比', dataIndex: 'percentage', key: 'percentage', render: (v) => `${v}%` },
                          { title: '平均退款', dataIndex: 'avg_refund_amount', key: 'avg_refund_amount', render: (v) => `¥${v}` },
                          { title: '典型原因', dataIndex: 'top_reasons', key: 'top_reasons', render: (reasons) => (
                            <Space wrap>{reasons?.map((r, i) => <Tag key={i}>{r}</Tag>)}</Space>
                          )},
                        ]}
                        rowKey="cluster_name"
                        size="small"
                        pagination={false}
                      />
                    ),
                  }]}
                  style={{ marginBottom: 12 }}
                />

                {/* Anomalies table */}
                {result.result.anomalies?.length > 0 && (
                  <Collapse
                    defaultActiveKey={[]}
                    items={[{
                      key: 'anomalies',
                      label: (
                        <span style={{ color: '#cf1322' }}>
                          异常检测 ({result.result.anomalies.length}项)
                        </span>
                      ),
                      children: (
                        <Table
                          dataSource={result.result.anomalies}
                          columns={[
                            { title: '退货单', dataIndex: 'return_id', key: 'return_id', width: 80 },
                            { title: '订单号', dataIndex: 'order_id', key: 'order_id', width: 140 },
                            {
                              title: '异常类型', dataIndex: 'anomaly_type', key: 'anomaly_type', width: 110,
                              render: (type) => {
                                const labels = { high_refund: '高额退款', repeated_return: '重复退货', suspicious_pattern: '可疑模式' };
                                const colors = { high_refund: 'red', repeated_return: 'orange', suspicious_pattern: 'purple' };
                                return <Tag color={colors[type] || 'default'}>{labels[type] || type}</Tag>;
                              },
                            },
                            {
                              title: '严重程度', dataIndex: 'severity', key: 'severity', width: 80,
                              render: (sev) => {
                                const colors = { high: 'red', medium: 'orange', low: 'green' };
                                return <Tag color={colors[sev] || 'default'}>{sev}</Tag>;
                              },
                            },
                            { title: '描述', dataIndex: 'description', key: 'description', ellipsis: true },
                          ]}
                          rowKey="return_id"
                          size="small"
                          pagination={false}
                        />
                      ),
                    }]}
                    style={{ marginBottom: 12 }}
                  />
                )}

                {/* Trends table */}
                {result.result.trends?.length > 0 && (
                  <Collapse
                    defaultActiveKey={[]}
                    items={[{
                      key: 'trends',
                      label: `退货趋势 (${result.result.trends.length}天)`,
                      children: (
                        <Table
                          dataSource={result.result.trends}
                          columns={[
                            { title: '日期', dataIndex: 'date', key: 'date' },
                            { title: '退货数', dataIndex: 'return_count', key: 'return_count', sorter: (a, b) => a.return_count - b.return_count },
                            { title: '退款金额', dataIndex: 'total_refund_amount', key: 'total_refund_amount', render: (v) => `¥${v}` },
                          ]}
                          rowKey="date"
                          size="small"
                          pagination={{ pageSize: 10 }}
                        />
                      ),
                    }]}
                  />
                )}
              </div>
            )}

            {/* Customer service results */}
            {result.result?.recent && (
              <div>
                <Text strong>最近客服会话 (共 {result.result.total_sessions} 个会话)</Text>
                <Table
                  dataSource={result.result.recent}
                  columns={[
                    { title: '会话ID', dataIndex: 'session_id', key: 'session_id' },
                    { title: '客户消息', dataIndex: 'user_message', key: 'user_message', ellipsis: true },
                    { title: '情绪', dataIndex: 'sentiment', key: 'sentiment', render: (s) => <Tag>{s}</Tag> },
                    { title: '时间', dataIndex: 'timestamp', key: 'timestamp' },
                  ]}
                  rowKey={(r, i) => `${r.session_id}-${i}`}
                  size="small"
                  pagination={false}
                />
              </div>
            )}

            {/* Generic message */}
            {result.result?.message && (
              <Paragraph style={{ padding: 12, background: '#fafafa', borderRadius: 6 }}>
                {result.result.message}
              </Paragraph>
            )}
          </Card>
        )}
      </div>
    </div>
  );
}
