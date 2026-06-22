import React, { useState, useEffect } from 'react';
import {
  Card, DatePicker, Button, Table, Statistic, Row, Col,
  Space, Typography, Tag, Alert,
} from 'antd';
import {
  BarChartOutlined, AlertOutlined, LineChartOutlined,
  ReloadOutlined, PieChartOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { returnAnalysis, getReturnSummary } from '../api';

const { RangePicker } = DatePicker;
const { Text } = Typography;

export default function ReturnAnalysisPanel() {
  const [dateRange, setDateRange] = useState(['2024-06-01', '2024-07-31']);
  const [loading, setLoading] = useState(false);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [data, setData] = useState(null);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await returnAnalysis({
        start_date: dateRange[0],
        end_date: dateRange[1],
        group_by: 'category',
      });
      setData(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchSummary = async () => {
    setSummaryLoading(true);
    try {
      const s = await getReturnSummary(dateRange[0], dateRange[1]);
      setSummary(s);
    } catch (e) {
      console.error('Summary fetch error:', e);
    } finally {
      setSummaryLoading(false);
    }
  };

  useEffect(() => {
    fetchSummary();
    fetchData();
  }, []);

  // Pie chart for clustering
  const pieOption = data?.clustering?.length > 0 ? {
    title: { text: '退货原因分布', left: 'center' },
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: {
      orient: 'vertical', left: 'left', type: 'scroll',
      textStyle: { fontSize: 11 },
    },
    series: [{
      type: 'pie',
      radius: ['30%', '60%'],
      center: ['55%', '55%'],
      data: data.clustering.map((c) => ({ name: c.cluster_name, value: c.count })),
      emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.5)' } },
    }],
  } : null;

  // Bar/Line chart for trends
  const trendOption = data?.trends?.length > 0 ? {
    title: { text: '退货趋势', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: data.trends.map((t) => t.date.slice(5)),
      axisLabel: { rotate: 45, fontSize: 10 },
    },
    yAxis: [
      { type: 'value', name: '退货数' },
      { type: 'value', name: '退款金额(¥)' },
    ],
    series: [
      { name: '退货数', type: 'bar', data: data.trends.map((t) => t.return_count), itemStyle: { color: '#5470c6' } },
      { name: '退款金额', type: 'line', yAxisIndex: 1, data: data.trends.map((t) => t.total_refund_amount), itemStyle: { color: '#fc8452' }, smooth: true },
    ],
    grid: { bottom: 80, top: 40 },
  } : null;

  // Anomaly table columns
  const anomalyColumns = [
    { title: '退货单', dataIndex: 'return_id', key: 'return_id', width: 80 },
    { title: '订单号', dataIndex: 'order_id', key: 'order_id', width: 140 },
    {
      title: '异常类型', dataIndex: 'anomaly_type', key: 'anomaly_type', width: 120,
      render: (type) => {
        const labels = {
          high_refund: '高额退款',
          repeated_return: '重复退货',
          suspicious_pattern: '可疑模式',
        };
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
    {
      title: '描述', dataIndex: 'description', key: 'description',
      ellipsis: true,
    },
  ];

  return (
    <div>
      {/* Header controls */}
      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <RangePicker
            onChange={(dates, dateStrings) => {
              if (dateStrings[0] && dateStrings[1]) {
                setDateRange([dateStrings[0], dateStrings[1]]);
              }
            }}
          />
          <Button type="primary" icon={<BarChartOutlined />} onClick={() => { fetchSummary(); fetchData(); }} loading={loading}>
            分析
          </Button>
          <Button icon={<ReloadOutlined />} onClick={() => { fetchSummary(); fetchData(); }}>
            刷新
          </Button>
        </Space>
      </Card>

      {error && <Alert message={error} type="error" showIcon style={{ marginBottom: 16 }} />}

      {/* Summary stats */}
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card loading={summaryLoading} size="small">
            <Statistic title="退货总数" value={summary?.total_returns || 0} suffix="单" />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={summaryLoading} size="small">
            <Statistic
              title="退款总额"
              value={summary?.total_refund_amount || 0}
              precision={2}
              prefix="¥"
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={summaryLoading} size="small">
            <Statistic
              title="通过率"
              value={summary?.approval_rate || 0}
              suffix="%"
              precision={1}
              valueStyle={{ color: (summary?.approval_rate || 0) > 70 ? '#3f8600' : '#cf1322' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={summaryLoading} size="small">
            <Statistic
              title="异常数"
              value={data?.anomalies?.length || 0}
              suffix="项"
              valueStyle={{ color: (data?.anomalies?.length || 0) > 5 ? '#cf1322' : '#3f8600' }}
            />
          </Card>
        </Col>
      </Row>

      {/* Charts */}
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={12}>
          <Card
            title={<Space><PieChartOutlined /> 聚类分析</Space>}
            loading={loading}
            styles={{ body: { padding: '12px' } }}
          >
            {pieOption ? (
              <ReactECharts
                option={pieOption}
                style={{ height: 320 }}
                notMerge
              />
            ) : (
              <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>暂无聚类数据</div>
            )}
          </Card>
        </Col>
        <Col span={12}>
          <Card
            title={<Space><LineChartOutlined /> 退货趋势</Space>}
            loading={loading}
            styles={{ body: { padding: '12px' } }}
          >
            {trendOption ? (
              <ReactECharts
                option={trendOption}
                style={{ height: 320 }}
                notMerge
              />
            ) : (
              <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>暂无趋势数据</div>
            )}
          </Card>
        </Col>
      </Row>

      {/* Clustering details table */}
      {data?.clustering?.length > 0 && (
        <Card title="退货原因聚类详情" size="small" style={{ marginBottom: 16 }}>
          <Table
            dataSource={data.clustering}
            columns={[
              { title: '类别', dataIndex: 'cluster_name', key: 'cluster_name' },
              { title: '数量', dataIndex: 'count', key: 'count', sorter: (a, b) => a.count - b.count },
              { title: '占比', dataIndex: 'percentage', key: 'percentage', render: (v) => `${v}%` },
              { title: '平均退款', dataIndex: 'avg_refund_amount', key: 'avg_refund_amount', render: (v) => `¥${v.toFixed(2)}` },
              { title: '典型原因', dataIndex: 'top_reasons', key: 'top_reasons', render: (reasons) => (
                <Space wrap>{reasons?.map((r, i) => <Tag key={i}>{r}</Tag>)}</Space>
              )},
            ]}
            rowKey="cluster_name"
            size="small"
            pagination={false}
          />
        </Card>
      )}

      {/* Anomalies */}
      {data?.anomalies?.length > 0 && (
        <Card
          title={<Space><AlertOutlined style={{ color: '#ff4d4f' }} /> 异常检测 ({data.anomalies.length}项)</Space>}
          size="small"
        >
          <Table
            dataSource={data.anomalies}
            columns={anomalyColumns}
            rowKey="return_id"
            size="small"
            pagination={{ pageSize: 5 }}
          />
        </Card>
      )}
    </div>
  );
}
