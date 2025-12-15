import React, { useState, useEffect } from 'react';
import { 
  Table, 
  Button, 
  Space, 
  Tag, 
  Typography, 
  Modal, 
  message,
  Spin,
  Empty,
  Tooltip,
  Form,
  Input,
  Upload,
  Progress
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { 
  EyeOutlined, 
  DeleteOutlined, 
  ReloadOutlined,
  FileTextOutlined,
  UserOutlined,
  MailOutlined,
  PhoneOutlined,
  FileTextOutlined as SummaryOutlined,
  CalendarOutlined,
  UploadOutlined,
  InboxOutlined,
  SyncOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { resumeAPI } from '../services/api';

const { Title, Text } = Typography;
const { confirm } = Modal;
const { Dragger } = Upload;

interface Resume {
  id: number;
  title: string;
  filename: string;
  file_size: number;
  file_type: string;
  name?: string;
  email?: string;
  phone?: string;
  summary?: string;
  processing_status: string;
  is_indexed: boolean;
  created_at: string;
  updated_at?: string;
}

const ResumeList: React.FC = () => {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(false);
  const [pagination, setPagination] = useState({
    current: 1,
    pageSize: 10,
    total: 0,
  });
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [fileList, setFileList] = useState<any[]>([]);
  const [uploadForm] = Form.useForm();
  const navigate = useNavigate();

  const fetchResumes = async (page: number = 1, size: number = 10) => {
    setLoading(true);
    try {
      const response = await resumeAPI.getResumes(page, size);
      setResumes(response.resumes);
      setPagination({
        current: response.page,
        pageSize: response.size,
        total: response.total,
      });
    } catch (error) {
      message.error('获取简历列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchResumes();
  }, []);

  const handleDelete = (id: number, title: string) => {
    confirm({
      title: '确认删除',
      content: `确定要删除简历"${title}"吗？`,
      okText: '确认',
      cancelText: '取消',
      onOk: async () => {
        try {
          await resumeAPI.deleteResume(id);
          message.success('删除成功');
          fetchResumes(pagination.current, pagination.pageSize);
        } catch (error) {
          message.error('删除失败');
        }
      },
    });
  };

  const handleReprocess = async (id: number) => {
    try {
      await resumeAPI.reprocessResume(id);
      message.success('重新处理成功');
      fetchResumes(pagination.current, pagination.pageSize);
    } catch (error) {
      message.error('重新处理失败');
    }
  };

  const handleRefresh = async (id: number) => {
    try {
      // 获取单个简历的最新信息
      const updatedResume = await resumeAPI.getResume(id);
      // 更新列表中的对应记录
      setResumes(prevResumes => 
        prevResumes.map(resume => 
          resume.id === id ? updatedResume : resume
        )
      );
      
      // 根据获取到的最新状态显示不同的提示
      if (updatedResume.processing_status === 'processing') {
        message.info('正在处理中，请等待');
      } else if (updatedResume.processing_status === 'completed') {
        message.success('处理完成，记录已刷新');
      } else if (updatedResume.processing_status === 'failed') {
        message.warning('处理失败，记录已刷新');
      } else {
        message.success('记录已刷新');
      }
    } catch (error) {
      message.error('刷新失败');
    }
  };

  const handleUpload = async (values: any) => {
    if (fileList.length === 0) {
      message.error('请选择要上传的文件');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    try {
      const formData = new FormData();
      const file = fileList[0].originFileObj || fileList[0];
      formData.append('file', file);
      
      let title = values.title?.trim();
      if (!title) {
        const fileName = fileList[0].name;
        title = fileName.replace(/\.[^/.]+$/, '');
        message.info(`未输入标题，将使用文件名作为标题: ${title}`);
      }
      
      formData.append('title', title);

      // 模拟上传进度
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

      await resumeAPI.uploadResume(formData);
      
      clearInterval(progressInterval);
      setUploadProgress(100);
      
      message.success('简历上传成功！');
      setUploadModalVisible(false);
      uploadForm.resetFields();
      setFileList([]);
      fetchResumes(pagination.current, pagination.pageSize);
    } catch (error: any) {
      console.error('上传错误详情:', error);
      message.error(`上传失败: ${error.response?.data?.detail || error.message || '请重试'}`);
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const uploadProps = {
    name: 'file',
    multiple: false,
    fileList,
    beforeUpload: (file: any) => {
      const isAllowedType = file.type === 'application/pdf' || 
                           file.type === 'application/msword' ||
                           file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
                           file.type === 'text/plain';
      
      if (!isAllowedType) {
        message.error('只支持 PDF、DOC、DOCX、TXT 格式的文件！');
        return false;
      }

      const isLt10M = file.size / 1024 / 1024 < 10;
      if (!isLt10M) {
        message.error('文件大小不能超过 10MB！');
        return false;
      }

      setFileList([file]);
      
      const currentTitle = uploadForm.getFieldValue('title');
      if (!currentTitle || currentTitle.trim() === '') {
        const fileName = file.name.replace(/\.[^/.]+$/, '');
        uploadForm.setFieldsValue({ title: fileName });
      }
      
      return false;
    },
    onRemove: () => {
      setFileList([]);
    },
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('zh-CN');
  };

  const columns: ColumnsType<Resume> = [
    {
      title: '姓名',
      dataIndex: 'name',
      key: 'name',
      width: 120,
      fixed: 'left' as const,
      render: (text: string) => (
        text ? (
          <Space>
            <UserOutlined />
            <Text>{text}</Text>
          </Space>
        ) : (
          <Text type="secondary">-</Text>
        )
      ),
    },
    {
      title: '电话',
      dataIndex: 'phone',
      key: 'phone',
      width: 140,
      render: (text: string) => (
        text ? (
          <Space>
            <PhoneOutlined />
            <Text>{text}</Text>
          </Space>
        ) : (
          <Text type="secondary">-</Text>
        )
      ),
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      width: 180,
      render: (text: string) => (
        text ? (
          <Space>
            <MailOutlined />
            <Text ellipsis style={{ maxWidth: 120 }}>
              {text}
            </Text>
          </Space>
        ) : (
          <Text type="secondary">-</Text>
        )
      ),
    },
    {
      title: '技能',
      dataIndex: 'skills',
      key: 'skills',
      width: 200,
      render: (text: string) => (
        text ? (
          <Tooltip title={text} placement="topLeft">
            <Space>
              <SummaryOutlined />
              <Text ellipsis style={{ maxWidth: 150 }}>
                {text}
              </Text>
            </Space>
          </Tooltip>
        ) : (
          <Text type="secondary">-</Text>
        )
      ),
    },
    {
      title: '处理状态',
      dataIndex: 'processing_status',
      key: 'processing_status',
      width: 100,
      render: (status: string) => {
        const statusConfig = {
          'pending': { color: 'default', text: '未处理' },
          'processing': { color: 'blue', text: '处理中' },
          'failed': { color: 'red', text: '已失败' },
          'completed': { color: 'green', text: '已处理' }
        };
        const config = statusConfig[status as keyof typeof statusConfig] || { color: 'default', text: '未知' };
        return <Tag color={config.color}>{config.text}</Tag>;
      },
      filters: [
        { text: '未处理', value: 'pending' },
        { text: '处理中', value: 'processing' },
        { text: '已失败', value: 'failed' },
        { text: '已处理', value: 'completed' },
      ],
      onFilter: (value: any, record: Resume) => record.processing_status === value,
    },
    {
      title: '索引状态',
      dataIndex: 'is_indexed',
      key: 'is_indexed',
      width: 100,
      render: (isIndexed: boolean) => (
        <Tag color={isIndexed ? 'blue' : 'default'}>
          {isIndexed ? '已索引' : '未索引'}
        </Tag>
      ),
      filters: [
        { text: '已索引', value: true },
        { text: '未索引', value: false },
      ],
      onFilter: (value: any, record: Resume) => record.is_indexed === value,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (date: string) => (
        <Space>
          <CalendarOutlined />
          <Text>{formatDate(date)}</Text>
        </Space>
      ),
      sorter: (a: Resume, b: Resume) => 
        new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
    },
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      width: 200,
      render: (text: string, record: Resume) => (
        <Space>
          <FileTextOutlined />
          <Tooltip title={text}>
            <Text ellipsis style={{ maxWidth: 150 }}>
              {text}
            </Text>
          </Tooltip>
        </Space>
      ),
    },
    {
      title: '操作',
      key: 'action',
      width: 200,
      fixed: 'right' as const,
      render: (_: any, record: Resume) => (
        <Space direction="vertical" size="small">
          <Space size="small">
            <Tooltip title="查看详情">
              <Button
                type="text"
                icon={<EyeOutlined />}
                onClick={() => navigate(`/resumes/${record.id}`)}
                size="small"
              >
                查看
              </Button>
            </Tooltip>
            <Tooltip title="刷新状态">
              <Button
                type="text"
                icon={<SyncOutlined />}
                onClick={() => handleRefresh(record.id)}
                disabled={record.processing_status !== 'processing'}
                size="small"
              >
                刷新
              </Button>
            </Tooltip>
          </Space>
          <Space size="small">
            <Tooltip title="重新处理">
              <Button
                type="text"
                icon={<ReloadOutlined />}
                onClick={() => handleReprocess(record.id)}
                disabled={record.processing_status !== 'completed'}
                size="small"
              >
                重新处理
              </Button>
            </Tooltip>
            <Tooltip title="删除简历">
              <Button
                type="text"
                danger
                icon={<DeleteOutlined />}
                onClick={() => handleDelete(record.id, record.title)}
                size="small"
              >
                删除
              </Button>
            </Tooltip>
          </Space>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={2}>简历管理</Title>
        <Button 
          type="primary" 
          onClick={() => setUploadModalVisible(true)}
          icon={<UploadOutlined />}
        >
          上传简历
        </Button>
      </div>

      <Spin spinning={loading}>
        <Table
          columns={columns}
          dataSource={resumes}
          rowKey="id"
          pagination={{
            current: pagination.current,
            pageSize: pagination.pageSize,
            total: pagination.total,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total, range) =>
              `第 ${range[0]}-${range[1]} 条，共 ${total} 条`,
            onChange: (page, size) => {
              fetchResumes(page, size);
            },
            onShowSizeChange: (current, size) => {
              fetchResumes(1, size);
            },
          }}
          scroll={{ x: 1000 }}
          locale={{
            emptyText: (
              <Empty 
                description="暂无简历"
                image={Empty.PRESENTED_IMAGE_SIMPLE}
              />
            ),
          }}
        />
      </Spin>

      <Modal
        title="上传简历"
        open={uploadModalVisible}
        onCancel={() => {
          setUploadModalVisible(false);
          uploadForm.resetFields();
          setFileList([]);
        }}
        footer={null}
        width={600}
      >
        <Form
          form={uploadForm}
          layout="vertical"
          onFinish={handleUpload}
        >
          <Form.Item
            name="title"
            label="简历标题"
            rules={[]}
            extra="如果不填写，将自动使用文件名作为标题"
          >
            <Input placeholder="请输入简历标题（可选）" />
          </Form.Item>

          <Form.Item label="选择文件">
            <Dragger {...uploadProps} style={{ marginBottom: 16 }}>
              <p className="ant-upload-drag-icon">
                <InboxOutlined />
              </p>
              <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
              <p className="ant-upload-hint">
                支持 PDF、DOC、DOCX、TXT 格式，文件大小不超过 10MB
              </p>
            </Dragger>
          </Form.Item>

          {uploading && (
            <Form.Item>
              <Progress percent={uploadProgress} status="active" />
            </Form.Item>
          )}

          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button 
                onClick={() => {
                  setUploadModalVisible(false);
                  uploadForm.resetFields();
                  setFileList([]);
                }}
              >
                取消
              </Button>
              <Button 
                type="primary" 
                htmlType="submit" 
                loading={uploading}
                icon={<UploadOutlined />}
              >
                上传简历
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default ResumeList;