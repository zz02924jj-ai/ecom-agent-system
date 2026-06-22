import React, { useState, useEffect } from 'react';
import { Layout, Tabs, Typography, Tag, Space, Badge } from 'antd';
import {
  CustomerServiceOutlined,
  AuditOutlined,
  SearchOutlined,
  ApiOutlined,
} from '@ant-design/icons';
import CustomerAssistPanel from './components/CustomerAssistPanel';
import ReturnAnalysisPanel from './components/ReturnAnalysisPanel';
import NaturalQuery from './components/NaturalQuery';
import { healthCheck } from './api';
import './App.css';

const { Header, Content, Footer } = Layout;
const { Text } = Typography;

function App() {
  const [backendStatus, setBackendStatus] = useState('checking');

  useEffect(() => {
    healthCheck()
      .then((res) => setBackendStatus('connected'))
      .catch(() => setBackendStatus('disconnected'));
  }, []);

  const tabItems = [
    {
      key: 'customer-assist',
      label: (
        <span>
          <CustomerServiceOutlined /> 客服辅助
        </span>
      ),
      children: <CustomerAssistPanel />,
    },
    {
      key: 'return-analysis',
      label: (
        <span>
          <AuditOutlined /> 退货分析
        </span>
      ),
      children: <ReturnAnalysisPanel />,
    },
    {
      key: 'natural-query',
      label: (
        <span>
          <SearchOutlined /> 自然语言查询
        </span>
      ),
      children: <NaturalQuery />,
    },
  ];

  return (
    <Layout className="app-layout">
      <Header className="app-header">
        <ApiOutlined style={{ fontSize: 24, color: '#1677ff' }} />
        <h2>智能员工工作台</h2>
        <Space style={{ marginLeft: 'auto' }}>
          <Text type="secondary" style={{ fontSize: 12 }}>
            多Agent协同系统
          </Text>
          <Badge
            status={backendStatus === 'connected' ? 'success' : backendStatus === 'checking' ? 'processing' : 'error'}
            text={
              <Text style={{ fontSize: 12 }}>
                {backendStatus === 'connected' ? '已连接' : backendStatus === 'checking' ? '检查中...' : '未连接'}
              </Text>
            }
          />
        </Space>
      </Header>
      <Content className="app-content">
        <Tabs
          defaultActiveKey="customer-assist"
          items={tabItems}
          size="large"
          style={{ height: '100%' }}
        />
      </Content>
      <Footer className="app-footer">
        智能员工工作台 v1.0.0 | 基于 MCP 协议的电商智能客服与退货分析系统
      </Footer>
    </Layout>
  );
}

export default App;
