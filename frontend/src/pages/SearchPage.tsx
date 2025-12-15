import React, { useState } from 'react';
import { 
  Card, 
  Input, 
  Button, 
  Space, 
  Typography, 
  Tabs, 
  List, 
  Tag,
  message,
  Spin,
  Empty
} from 'antd';
import { SearchOutlined, FileTextOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { searchAPI } from '../services/api';

const { Title, Text } = Typography;
const { Search } = Input;
const { TabPane } = Tabs;

interface SearchResult {
  resume_id: number;
  title: string;
  content: string;
  score: number;
  metadata?: any;
}

const SearchPage: React.FC = () => {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [activeTab, setActiveTab] = useState('semantic');
  const navigate = useNavigate();

  const handleSearch = async (searchQuery: string, searchType: string = 'semantic') => {
    if (!searchQuery.trim()) {
      message.warning('请输入搜索关键词');
      return;
    }

    setLoading(true);
    setQuery(searchQuery);

    try {
      let response;
      switch (searchType) {
        case 'semantic':
          response = await searchAPI.semanticSearch(searchQuery, 10);
          break;
        case 'keyword':
          response = await searchAPI.keywordSearch(searchQuery, 10);
          break;
        case 'hybrid':
          response = await searchAPI.hybridSearch(searchQuery, 10);
          break;
        default:
          response = await searchAPI.semanticSearch(searchQuery, 10);
      }
      
      setResults(response.results || []);
    } catch (error) {
      message.error('搜索失败，请重试');
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  const handleTabChange = (key: string) => {
    setActiveTab(key);
    if (query) {
      handleSearch(query, key);
    }
  };

  const formatScore = (score: number) => {
    return (score * 100).toFixed(1) + '%';
  };

  const highlightText = (text: string, query: string) => {
    if (!query) return text;
    const regex = new RegExp(`(${query})`, 'gi');
    return text.replace(regex, '<mark>$1</mark>');
  };

  return (
    <div>
      <Title level={2}>智能搜索</Title>
      
      <Card style={{ marginBottom: 24 }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Search
            placeholder="输入搜索关键词，如：Python开发、前端工程师、数据分析等"
            enterButton={<SearchOutlined />}
            size="large"
            onSearch={(value) => handleSearch(value, activeTab)}
            loading={loading}
            style={{ width: '100%' }}
          />
          
          <Tabs activeKey={activeTab} onChange={handleTabChange}>
            <TabPane tab="语义搜索" key="semantic">
              <Text type="secondary">
                基于AI语义理解，找到与查询意图最相关的简历内容
              </Text>
            </TabPane>
            <TabPane tab="关键词搜索" key="keyword">
              <Text type="secondary">
                基于关键词匹配，精确查找包含特定词汇的简历
              </Text>
            </TabPane>
            <TabPane tab="混合搜索" key="hybrid">
              <Text type="secondary">
                结合语义搜索和关键词搜索，提供更全面的搜索结果
              </Text>
            </TabPane>
          </Tabs>
        </Space>
      </Card>

      <Spin spinning={loading}>
        {results.length === 0 && query ? (
          <Empty 
            description="未找到相关简历"
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        ) : results.length > 0 ? (
          <Card title={`搜索结果 (${results.length} 条)`}>
            <List
              dataSource={results}
              renderItem={(item) => (
                <List.Item>
                  <Card
                    size="small"
                    title={
                      <Space>
                        <FileTextOutlined />
                        {item.title}
                        <Tag color="blue">{formatScore(item.score)}</Tag>
                      </Space>
                    }
                    extra={
                      <Button 
                        type="link" 
                        onClick={() => navigate(`/resumes/${item.resume_id}`)}
                      >
                        查看详情
                      </Button>
                    }
                    style={{ width: '100%' }}
                  >
                    <div 
                      dangerouslySetInnerHTML={{
                        __html: highlightText(item.content, query)
                      }}
                      style={{ 
                        maxHeight: '100px', 
                        overflow: 'hidden',
                        textOverflow: 'ellipsis'
                      }}
                    />
                  </Card>
                </List.Item>
              )}
            />
          </Card>
        ) : (
          <Card>
            <div style={{ textAlign: 'center', padding: '40px 0' }}>
              <SearchOutlined style={{ fontSize: '48px', color: '#d9d9d9' }} />
              <Title level={4} type="secondary" style={{ marginTop: 16 }}>
                开始搜索简历
              </Title>
              <Text type="secondary">
                输入关键词搜索相关简历，支持语义搜索、关键词搜索和混合搜索
              </Text>
            </div>
          </Card>
        )}
      </Spin>
    </div>
  );
};

export default SearchPage;