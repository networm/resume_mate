import React, { useState, useEffect, useCallback } from 'react';
import { 
  Card, 
  Typography, 
  Space, 
  Tag, 
  Button, 
  Spin, 
  message,
  Descriptions,
  Table
} from 'antd';
import { 
  ArrowLeftOutlined, 
  ReloadOutlined
} from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import { resumeAPI } from '../services/api';

const { Title, Text, Paragraph } = Typography;

interface Resume {
  id: number;
  title: string;
  filename: string;
  file_size: number;
  file_type: string;
  content?: string;
  summary?: string;
  name?: string;
  email?: string;
  phone?: string;
  education?: string;
  experience?: string;
  skills?: string;
  processing_status: string;
  is_indexed: boolean;
  created_at: string;
  updated_at?: string;
}

const ResumeDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [resume, setResume] = useState<Resume | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchResume = useCallback(async () => {
    if (!id) return;
    
    setLoading(true);
    try {
      const response = await resumeAPI.getResume(parseInt(id));
      setResume(response);
    } catch (error) {
      message.error('获取简历详情失败');
      navigate('/resumes');
    } finally {
      setLoading(false);
    }
  }, [id, navigate]);

  useEffect(() => {
    fetchResume();
  }, [fetchResume]);

  const handleReprocess = async () => {
    if (!resume) return;
    
    try {
      await resumeAPI.reprocessResume(resume.id);
      message.success('重新处理成功');
      fetchResume();
    } catch (error) {
      message.error('重新处理失败');
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('zh-CN');
  };

  // 解析教育背景数据
  const parseEducationData = (educationStr: string) => {
    try {
      // 尝试解析为JSON数组
      const data = JSON.parse(educationStr);
      if (Array.isArray(data)) {
        return data.map((item, index) => ({
          key: index,
          school: item.school || item.学校 || '-',
          major: item.major || item.专业 || '-',
          degree: item.degree || item.学历 || '-',
          time: item.time || item.start_date || item.开始时间 || item.end_date || item.结束时间 || '-'
        }));
      }
      // 如果是单个对象，转换为数组
      if (typeof data === 'object' && data !== null) {
        return [{
          key: 0,
          school: data.school || data.学校 || '-',
          major: data.major || data.专业 || '-',
          degree: data.degree || data.学历 || '-',
          time: data.time || data.start_date || data.开始时间 || data.end_date || data.结束时间 || '-'
        }];
      }
      return [];
    } catch (error) {
      // 尝试解析Python字典格式的字符串
      try {
        // 处理类似 "{'school': '上海外国语大学贤达经济人文学院', 'major': '西班牙语专业', 'degree': None, 'time': '2021.9—2025.9'}" 的格式
        const cleanStr = educationStr.replace(/'/g, '"').replace(/None/g, 'null');
        const data = JSON.parse(cleanStr);
        return [{
          key: 0,
          school: data.school || data.学校 || '-',
          major: data.major || data.专业 || '-',
          degree: data.degree || data.学历 || '-',
          time: data.time || data.start_date || data.开始时间 || data.end_date || data.结束时间 || '-'
        }];
      } catch (parseError) {
        // 如果都解析失败，返回原始文本
        return [{
          key: 0,
          school: '-',
          major: '-',
          degree: '-',
          time: educationStr
        }];
      }
    }
  };

  // 解析工作经历数据
  const parseExperienceData = (experienceStr: string) => {
    try {
      // 尝试解析为JSON数组
      const data = JSON.parse(experienceStr);
      if (Array.isArray(data)) {
        return data.map((item, index) => ({
          key: index,
          company: item.company || item.公司 || '-',
          position: item.position || item.职位 || '-',
          time: item.time || item.start_date || item.开始时间 || item.end_date || item.结束时间 || '-'
        }));
      }
      // 如果是单个对象，转换为数组
      if (typeof data === 'object' && data !== null) {
        return [{
          key: 0,
          company: data.company || data.公司 || '-',
          position: data.position || data.职位 || '-',
          time: data.time || data.start_date || data.开始时间 || data.end_date || data.结束时间 || '-'
        }];
      }
      return [];
    } catch (error) {
      // 尝试解析Python字典格式的字符串
      try {
        // 处理类似 "[{'company': '公司名', 'position': '职位', 'time': '2021.9—2025.9'}]" 的格式
        const cleanStr = experienceStr.replace(/'/g, '"').replace(/None/g, 'null');
        const data = JSON.parse(cleanStr);
        
        if (Array.isArray(data)) {
          return data.map((item, index) => ({
            key: index,
            company: item.company || item.公司 || '-',
            position: item.position || item.职位 || '-',
            time: item.time || item.start_date || item.开始时间 || item.end_date || item.结束时间 || '-'
          }));
        }
        
        // 如果是单个对象
        if (typeof data === 'object' && data !== null) {
          return [{
            key: 0,
            company: data.company || data.公司 || '-',
            position: data.position || data.职位 || '-',
            time: data.time || data.start_date || data.开始时间 || data.end_date || data.结束时间 || '-'
          }];
        }
        
        return [];
      } catch (parseError) {
        // 如果都解析失败，返回原始文本
        return [{
          key: 0,
          company: '-',
          position: '-',
          time: experienceStr
        }];
      }
    }
  };

  // 教育背景表格列定义
  const educationColumns = [
    {
      title: '学校',
      dataIndex: 'school',
      key: 'school',
    },
    {
      title: '专业',
      dataIndex: 'major',
      key: 'major',
    },
    {
      title: '学历',
      dataIndex: 'degree',
      key: 'degree',
    },
    {
      title: '时间',
      dataIndex: 'time',
      key: 'time',
    },
  ];

  // 工作经历表格列定义
  const experienceColumns = [
    {
      title: '公司',
      dataIndex: 'company',
      key: 'company',
    },
    {
      title: '职位',
      dataIndex: 'position',
      key: 'position',
    },
    {
      title: '时间',
      dataIndex: 'time',
      key: 'time',
    },
  ];

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!resume) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Text>简历不存在</Text>
      </div>
    );
  }

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Button 
          icon={<ArrowLeftOutlined />} 
          onClick={() => navigate('/resumes')}
          style={{ marginRight: 16 }}
        >
          返回列表
        </Button>
        <Title level={2} style={{ display: 'inline' }}>
          {resume.title}
        </Title>
      </div>

      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* 基本信息 */}
        <Card title="基本信息">
          <Descriptions column={2}>
            <Descriptions.Item label="文件名">
              {resume.filename}
            </Descriptions.Item>
            <Descriptions.Item label="文件大小">
              {formatFileSize(resume.file_size)}
            </Descriptions.Item>
            <Descriptions.Item label="文件类型">
              {resume.file_type}
            </Descriptions.Item>
            <Descriptions.Item label="处理状态">
              <Tag color={
                resume.processing_status === 'completed' ? 'green' :
                resume.processing_status === 'processing' ? 'blue' :
                resume.processing_status === 'failed' ? 'red' : 'orange'
              }>
                {resume.processing_status === 'completed' ? '已完成' :
                 resume.processing_status === 'processing' ? '处理中' :
                 resume.processing_status === 'failed' ? '失败' : '未处理'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="索引状态">
              <Tag color={resume.is_indexed ? 'blue' : 'default'}>
                {resume.is_indexed ? '已索引' : '未索引'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {formatDate(resume.created_at)}
            </Descriptions.Item>
          </Descriptions>
        </Card>

        {/* 提取的信息 */}
        {(resume.name || resume.email || resume.phone) && (
          <Card title="联系信息">
            <Descriptions column={2}>
              {resume.name && (
                <Descriptions.Item label="姓名">
                  {resume.name}
                </Descriptions.Item>
              )}
              {resume.email && (
                <Descriptions.Item label="邮箱">
                  {resume.email}
                </Descriptions.Item>
              )}
              {resume.phone && (
                <Descriptions.Item label="电话">
                  {resume.phone}
                </Descriptions.Item>
              )}
            </Descriptions>
          </Card>
        )}

        {/* 教育背景 */}
        {resume.education && (
          <Card title="教育背景">
            <Table
              columns={educationColumns}
              dataSource={parseEducationData(resume.education)}
              pagination={false}
              size="small"
              scroll={{ x: 800 }}
            />
          </Card>
        )}

        {/* 工作经历 */}
        {resume.experience && (
          <Card title="工作经历">
            <Table
              columns={experienceColumns}
              dataSource={parseExperienceData(resume.experience)}
              pagination={false}
              size="small"
              scroll={{ x: 800 }}
            />
          </Card>
        )}

        {/* 技能 */}
        {resume.skills && (
          <Card title="技能">
            <Paragraph>{resume.skills}</Paragraph>
          </Card>
        )}

        {/* 简历摘要 */}
        {resume.summary && (
          <Card title="简历摘要">
            <Paragraph>{resume.summary}</Paragraph>
          </Card>
        )}

        {/* 完整内容 */}
        {resume.content && (
          <Card 
            title="完整内容"
            extra={
              <Button 
                icon={<ReloadOutlined />}
                onClick={handleReprocess}
              >
                重新处理
              </Button>
            }
          >
            <div style={{ 
              maxHeight: '500px', 
              overflow: 'auto',
              padding: '16px',
              backgroundColor: '#f5f5f5',
              borderRadius: '6px'
            }}>
              <pre style={{ 
                whiteSpace: 'pre-wrap', 
                wordWrap: 'break-word',
                margin: 0,
                fontFamily: 'inherit'
              }}>
                {resume.content}
              </pre>
            </div>
          </Card>
        )}
      </Space>
    </div>
  );
};

export default ResumeDetail;