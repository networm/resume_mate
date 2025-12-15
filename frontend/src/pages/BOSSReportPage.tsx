import React, { useState, useEffect } from 'react';
import {
  Card,
  DatePicker,
  Row,
  Col,
  Statistic,
  Table,
  Button,
  Spin,
  message,
  Typography,
  Space,
  Tag,
  Empty
} from 'antd';
import {
  CalendarOutlined,
  TeamOutlined,
  MessageOutlined,
  FileSearchOutlined,
  ReloadOutlined,
  BarChartOutlined
} from '@ant-design/icons';
import dayjs from 'dayjs';
import { bossAPI } from '../services/api';

const { Title, Paragraph } = Typography;

interface BOSSReport {
  id: number;
  report_date: string;
  total_resumes: number;
  total_interactions: number;
  total_messages: number;
  total_replies: number;
  summary: string;
  insights: string;
  recommendations: string;
  report_content: any;
  created_at: string;
}

interface BOSSInteraction {
  id: number;
  boss_resume_id: number;
  interaction_type: string;
  content: string;
  ai_decision: string;
  executed_at: string;
  result: any;
  status: string;
  created_at: string;
}

const BOSSReportPage: React.FC = () => {
  const [selectedDate, setSelectedDate] = useState(dayjs());
  const [report, setReport] = useState<BOSSReport | null>(null);
  const [interactions, setInteractions] = useState<BOSSInteraction[]>([]);
  const [loading, setLoading] = useState(false);
  const [interactionsLoading, setInteractionsLoading] = useState(false);

  useEffect(() => {
    fetchReport();
    fetchInteractions();
  }, [selectedDate]); // eslint-disable-line react-hooks/exhaustive-deps

  const fetchReport = async () => {
    try {
      setLoading(true);
      const dateStr = selectedDate.format('YYYY-MM-DD');
      const response = await bossAPI.getDailyReport(dateStr);
      setReport(response);
    } catch (error) {
      console.error('获取报告失败:', error);
      setReport(null);
    } finally {
      setLoading(false);
    }
  };

  const fetchInteractions = async () => {
    try {
      setInteractionsLoading(true);
      const response = await bossAPI.getInteractions(10, 0);
      setInteractions(response);
    } catch (error) {
      console.error('获取操作历史失败:', error);
      setInteractions([]);
    } finally {
      setInteractionsLoading(false);
    }
  };

  const generateReport = async () => {
    try {
      setLoading(true);
      const dateStr = selectedDate.format('YYYY-MM-DD');
      await bossAPI.generateReport(dateStr);
      message.success('报告生成成功');
      fetchReport();
    } catch (error) {
      message.error('报告生成失败');
    } finally {
      setLoading(false);
    }
  };

  const handleDateChange = (date: any) => {
    if (date) {
      setSelectedDate(date);
    }
  };

  const interactionColumns = [
    {
      title: '操作类型',
      dataIndex: 'interaction_type',
      key: 'interaction_type',
      render: (type: string) => {
        const typeMap: { [key: string]: { color: string; text: string } } = {
          search: { color: 'blue', text: '搜索' },
          message: { color: 'green', text: '发送消息' },
          reply: { color: 'orange', text: '回复消息' },
          view: { color: 'purple', text: '查看简历' }
        };
        const config = typeMap[type] || { color: 'default', text: type };
        return <Tag color={config.color}>{config.text}</Tag>;
      }
    },
    {
      title: '内容',
      dataIndex: 'content',
      key: 'content',
      ellipsis: true,
      render: (content: string) => content || '-'
    },
    {
      title: 'AI决策',
      dataIndex: 'ai_decision',
      key: 'ai_decision',
      ellipsis: true,
      render: (decision: string) => decision || '-'
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const statusMap: { [key: string]: { color: string; text: string } } = {
          success: { color: 'green', text: '成功' },
          failed: { color: 'red', text: '失败' },
          pending: { color: 'orange', text: '进行中' }
        };
        const config = statusMap[status] || { color: 'default', text: status };
        return <Tag color={config.color}>{config.text}</Tag>;
      }
    },
    {
      title: '执行时间',
      dataIndex: 'executed_at',
      key: 'executed_at',
      render: (time: string) => time ? dayjs(time).format('MM-DD HH:mm') : '-'
    }
  ];

  return (
    <div style={{ padding: '24px' }}>
      <Card style={{ marginBottom: '24px' }}>
        <Row justify="space-between" align="middle">
          <Col>
            <Title level={3} style={{ margin: 0 }}>
              <BarChartOutlined style={{ marginRight: 8 }} />
              BOSS招聘报告
            </Title>
          </Col>
          <Col>
            <Space>
              <DatePicker
                value={selectedDate}
                onChange={handleDateChange}
                format="YYYY-MM-DD"
                placeholder="选择日期"
                suffixIcon={<CalendarOutlined />}
              />
              <Button
                type="primary"
                icon={<ReloadOutlined />}
                onClick={generateReport}
                loading={loading}
              >
                生成报告
              </Button>
            </Space>
          </Col>
        </Row>
      </Card>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '50px' }}>
          <Spin size="large" />
        </div>
      ) : report ? (
        <>
          {/* 报告概览 */}
          <Card title="报告概览" style={{ marginBottom: '24px' }}>
            <Row gutter={[16, 16]}>
              <Col xs={24} sm={12} md={6}>
                <Statistic
                  title="新增简历"
                  value={report.total_resumes}
                  prefix={<TeamOutlined style={{ color: '#1890ff' }} />}
                  valueStyle={{ color: '#1890ff' }}
                />
              </Col>
              <Col xs={24} sm={12} md={6}>
                <Statistic
                  title="总互动数"
                  value={report.total_interactions}
                  prefix={<MessageOutlined style={{ color: '#52c41a' }} />}
                  valueStyle={{ color: '#52c41a' }}
                />
              </Col>
              <Col xs={24} sm={12} md={6}>
                <Statistic
                  title="发送消息"
                  value={report.total_messages}
                  prefix={<FileSearchOutlined style={{ color: '#fa8c16' }} />}
                  valueStyle={{ color: '#fa8c16' }}
                />
              </Col>
              <Col xs={24} sm={12} md={6}>
                <Statistic
                  title="回复消息"
                  value={report.total_replies}
                  prefix={<MessageOutlined style={{ color: '#722ed1' }} />}
                  valueStyle={{ color: '#722ed1' }}
                />
              </Col>
            </Row>
          </Card>

          {/* AI分析内容 */}
          <Row gutter={[16, 16]}>
            <Col xs={24} lg={8}>
              <Card title="总结" size="small">
                <Paragraph>{report.summary}</Paragraph>
              </Card>
            </Col>
            <Col xs={24} lg={8}>
              <Card title="洞察" size="small">
                <Paragraph>{report.insights}</Paragraph>
              </Card>
            </Col>
            <Col xs={24} lg={8}>
              <Card title="建议" size="small">
                <Paragraph>{report.recommendations}</Paragraph>
              </Card>
            </Col>
          </Row>
        </>
      ) : (
        <Card>
          <Empty
            description="暂无报告数据"
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          >
            <Button type="primary" onClick={generateReport}>
              生成报告
            </Button>
          </Empty>
        </Card>
      )}

      {/* 操作历史 */}
      <Card title="最近操作历史" style={{ marginTop: '24px' }}>
        <Table
          columns={interactionColumns}
          dataSource={interactions}
          loading={interactionsLoading}
          rowKey="id"
          pagination={{
            pageSize: 10,
            showSizeChanger: false,
            showQuickJumper: true
          }}
          size="small"
        />
      </Card>
    </div>
  );
};

export default BOSSReportPage;
