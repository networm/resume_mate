import React from 'react';
import { Layout, Typography, Space } from 'antd';
import { FileTextOutlined } from '@ant-design/icons';

const { Header } = Layout;
const { Title } = Typography;

const AppHeader: React.FC = () => {
  return (
    <Header style={{ 
      background: '#fff', 
      padding: '0 24px',
      boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
      display: 'flex',
      alignItems: 'center'
    }}>
      <Space align="center">
        <FileTextOutlined style={{ fontSize: '24px', color: '#1890ff' }} />
        <Title level={3} style={{ margin: 0, color: '#1890ff' }}>
          Resume Mate
        </Title>
      </Space>
    </Header>
  );
};

export default AppHeader;