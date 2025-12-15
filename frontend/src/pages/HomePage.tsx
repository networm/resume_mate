import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Spin, message } from 'antd';
import { 
  FileTextOutlined, 
  CheckCircleOutlined, 
  DatabaseOutlined, 
  UnorderedListOutlined,
  TeamOutlined,
  MessageOutlined,
  FileSearchOutlined
} from '@ant-design/icons';
import { knowledgeAPI, bossAPI } from '../services/api';

interface KnowledgeStats {
  total_resumes: number;
  processed_resumes: number;
  indexed_resumes: number;
  vector_documents: number;
  processing_rate: number;
  indexing_rate: number;
}

const HomePage: React.FC = () => {
  const [stats, setStats] = useState<KnowledgeStats | null>(null);
  const [bossStats, setBossStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      setLoading(true);
      const [knowledgeResponse, bossResponse] = await Promise.all([
        knowledgeAPI.getStats(),
        bossAPI.getStats().catch(() => null) // 如果BOSS API失败，不阻塞页面加载
      ]);
      setStats(knowledgeResponse);
      setBossStats(bossResponse);
    } catch (error) {
      message.error('获取统计信息失败');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div style={{ padding: '24px' }}>
      <Card title="统计概览" style={{ marginBottom: '24px' }}>
        <Row gutter={[16, 16]}>
          <Col xs={24} sm={12} md={6}>
            <Card size="small" style={{ textAlign: 'center' }}>
              <Statistic
                title="总简历数"
                value={stats?.total_resumes || 0}
                prefix={<FileTextOutlined style={{ color: '#1890ff' }} />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} md={6}>
            <Card size="small" style={{ textAlign: 'center' }}>
              <Statistic
                title="已处理简历"
                value={stats?.processed_resumes || 0}
                prefix={<CheckCircleOutlined style={{ color: '#52c41a' }} />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} md={6}>
            <Card size="small" style={{ textAlign: 'center' }}>
              <Statistic
                title="已索引简历"
                value={stats?.indexed_resumes || 0}
                prefix={<DatabaseOutlined style={{ color: '#722ed1' }} />}
                valueStyle={{ color: '#722ed1' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} md={6}>
            <Card size="small" style={{ textAlign: 'center' }}>
              <Statistic
                title="向量文档数"
                value={stats?.vector_documents || 0}
                prefix={<UnorderedListOutlined style={{ color: '#eb2f96' }} />}
                valueStyle={{ color: '#eb2f96' }}
              />
            </Card>
          </Col>
        </Row>
      </Card>

      <Row gutter={[16, 16]}>
        <Col xs={24} md={12}>
          <Card title="处理进度" size="small">
            <Statistic
              title="处理率"
              value={stats?.processing_rate || 0}
              suffix="%"
              precision={1}
            />
          </Card>
        </Col>
        <Col xs={24} md={12}>
          <Card title="索引进度" size="small">
            <Statistic
              title="索引率"
              value={stats?.indexing_rate || 0}
              suffix="%"
              precision={1}
            />
          </Card>
        </Col>
      </Row>

      {/* BOSS招聘统计 */}
      {bossStats && (
        <Card title="BOSS招聘统计" style={{ marginTop: '24px' }}>
          <Row gutter={[16, 16]}>
            <Col xs={24} sm={12} md={6}>
              <Card size="small" style={{ textAlign: 'center' }}>
                <Statistic
                  title="BOSS简历"
                  value={bossStats?.total_resumes || 0}
                  prefix={<TeamOutlined style={{ color: '#fa8c16' }} />}
                  valueStyle={{ color: '#fa8c16' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={12} md={6}>
              <Card size="small" style={{ textAlign: 'center' }}>
                <Statistic
                  title="今日新增"
                  value={bossStats?.today_resumes || 0}
                  prefix={<FileSearchOutlined style={{ color: '#13c2c2' }} />}
                  valueStyle={{ color: '#13c2c2' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={12} md={6}>
              <Card size="small" style={{ textAlign: 'center' }}>
                <Statistic
                  title="总互动数"
                  value={bossStats?.total_interactions || 0}
                  prefix={<MessageOutlined style={{ color: '#2f54eb' }} />}
                  valueStyle={{ color: '#2f54eb' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={12} md={6}>
              <Card size="small" style={{ textAlign: 'center' }}>
                <Statistic
                  title="同步率"
                  value={bossStats?.sync_rate || 0}
                  suffix="%"
                  precision={1}
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
          </Row>
        </Card>
      )}
    </div>
  );
};

export default HomePage;