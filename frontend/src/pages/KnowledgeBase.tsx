import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Typography, 
  Space, 
  Button, 
  Statistic, 
  Row, 
  Col, 
  message,
  Spin,
  Progress,
  Tag
} from 'antd';
import { 
  DatabaseOutlined, 
  ReloadOutlined, 
  UnorderedListOutlined,
  FileTextOutlined
} from '@ant-design/icons';
import { knowledgeAPI } from '../services/api';

const { Title, Text } = Typography;

interface KnowledgeStats {
  total_resumes: number;
  processed_resumes: number;
  indexed_resumes: number;
  vector_documents: number;
  processing_rate: number;
  indexing_rate: number;
}

const KnowledgeBase: React.FC = () => {
  const [stats, setStats] = useState<KnowledgeStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [indexing, setIndexing] = useState(false);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const response = await knowledgeAPI.getStats();
      setStats(response);
    } catch (error) {
      message.error('获取知识库统计失败');
    } finally {
      setLoading(false);
    }
  };

  const handleIndexAll = async () => {
    setIndexing(true);
    try {
      const response = await knowledgeAPI.indexAllResumes();
      message.success(response.message);
      fetchStats();
    } catch (error) {
      message.error('批量建立索引失败');
    } finally {
      setIndexing(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const formatPercentage = (value: number) => {
    return (value * 100).toFixed(1);
  };

  return (
    <div>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={2}>
          <DatabaseOutlined /> 知识库管理
        </Title>
        <Space>
          <Button 
            icon={<ReloadOutlined />} 
            onClick={fetchStats}
            loading={loading}
          >
            刷新统计
          </Button>
          <Button 
            type="primary"
            icon={<UnorderedListOutlined />}
            onClick={handleIndexAll}
            loading={indexing}
          >
            批量建立索引
          </Button>
        </Space>
      </div>

      <Spin spinning={loading}>
        {stats && (
          <Space direction="vertical" size="large" style={{ width: '100%' }}>
            {/* 统计概览 */}
            <Card title="统计概览">
              <Row gutter={16}>
                <Col span={6}>
                  <Statistic
                    title="总简历数"
                    value={stats.total_resumes}
                    prefix={<FileTextOutlined />}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="已处理简历"
                    value={stats.processed_resumes}
                    prefix={<FileTextOutlined />}
                    valueStyle={{ color: '#3f8600' }}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="已索引简历"
                    value={stats.indexed_resumes}
                    prefix={<DatabaseOutlined />}
                    valueStyle={{ color: '#1890ff' }}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="向量文档数"
                    value={stats.vector_documents}
                    prefix={<UnorderedListOutlined />}
                    valueStyle={{ color: '#722ed1' }}
                  />
                </Col>
              </Row>
            </Card>

            {/* 处理进度 */}
            <Card title="处理进度">
              <Row gutter={16}>
                <Col span={12}>
                  <div style={{ marginBottom: 16 }}>
                    <Text strong>文档处理进度</Text>
                    <Progress 
                      percent={parseFloat(formatPercentage(stats.processing_rate))}
                      status={stats.processing_rate === 1 ? 'success' : 'active'}
                    />
                    <Text type="secondary">
                      {stats.processed_resumes} / {stats.total_resumes} 个简历已处理
                    </Text>
                  </div>
                </Col>
                <Col span={12}>
                  <div style={{ marginBottom: 16 }}>
                    <Text strong>索引建立进度</Text>
                    <Progress 
                      percent={parseFloat(formatPercentage(stats.indexing_rate))}
                      status={stats.indexing_rate === 1 ? 'success' : 'active'}
                    />
                    <Text type="secondary">
                      {stats.indexed_resumes} / {stats.total_resumes} 个简历已建立索引
                    </Text>
                  </div>
                </Col>
              </Row>
            </Card>

            {/* 知识库状态 */}
            <Card title="知识库状态">
              <Space direction="vertical" style={{ width: '100%' }}>
                <div>
                  <Text strong>处理状态：</Text>
                  <Tag color={stats.processing_rate === 1 ? 'green' : 'orange'}>
                    {stats.processing_rate === 1 ? '全部已处理' : '部分已处理'}
                  </Tag>
                </div>
                <div>
                  <Text strong>索引状态：</Text>
                  <Tag color={stats.indexing_rate === 1 ? 'green' : 'blue'}>
                    {stats.indexing_rate === 1 ? '全部已索引' : '部分已索引'}
                  </Tag>
                </div>
                <div>
                  <Text strong>向量数据库：</Text>
                  <Tag color="blue">
                    {stats.vector_documents} 个文档片段
                  </Tag>
                </div>
              </Space>
            </Card>

            {/* 操作说明 */}
            <Card title="操作说明">
              <Space direction="vertical" style={{ width: '100%' }}>
                <Text>
                  • <Text strong>文档处理：</Text>上传简历后，系统会自动提取文本内容并分析关键信息
                </Text>
                <Text>
                  • <Text strong>建立索引：</Text>为简历内容建立向量索引，支持语义搜索功能
                </Text>
                <Text>
                  • <Text strong>批量操作：</Text>可以批量为所有已处理的简历建立索引
                </Text>
                <Text>
                  • <Text strong>搜索功能：</Text>建立索引后，可以使用智能搜索功能查找相关简历
                </Text>
              </Space>
            </Card>
          </Space>
        )}
      </Spin>
    </div>
  );
};

export default KnowledgeBase;