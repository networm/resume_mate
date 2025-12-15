import React, { useState, useEffect, useRef } from 'react';
import {
  Layout,
  Input,
  Button,
  List,
  Typography,
  Space,
  Avatar,
  Tag,
  message,
  Spin,
  Empty,
  Modal,
  Popconfirm
} from 'antd';
import {
  SendOutlined,
  RobotOutlined,
  UserOutlined,
  PlusOutlined,
  DeleteOutlined,
  MessageOutlined
} from '@ant-design/icons';
import { chatAPI } from '../services/api';
import { bossPluginAPI } from '../services/bossPluginAPI';
import { BOSSInstructionParser, BOSSInstruction } from '../utils/bossInstructionParser';

const { Content, Sider } = Layout;
const { TextArea } = Input;
const { Title, Text } = Typography;

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp?: string;
  sources?: Array<{
    title: string;
    filename: string;
    resume_id: number;
    relevance: number;
  }>;
  boss_operation?: {
    success: boolean;
    operation: string;
    candidates?: any[];
    messages?: any[];
    replied_count?: number;
    synced_resumes?: any[];
  };
  instructionsExecuted?: boolean; // 标记指令是否已执行
}

interface ChatSession {
  id: string;
  title: string;
  description?: string;
  messages: ChatMessage[];
  created_at: string;
  updated_at?: string;
  is_active: boolean;
}

const ChatPage: React.FC = () => {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSession, setCurrentSession] = useState<ChatSession | null>(null);
  const [inputValue, setInputValue] = useState('');
  const [sessionsLoading, setSessionsLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [newSessionModalVisible, setNewSessionModalVisible] = useState(false);
  const [newSessionTitle, setNewSessionTitle] = useState('');

  // 滚动到底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [currentSession?.messages]);

  // 加载会话列表
  const loadSessions = async () => {
    setSessionsLoading(true);
    try {
      const response = await chatAPI.getSessions(20, 0);
      setSessions(response);
    } catch (error) {
      message.error('加载会话列表失败');
    } finally {
      setSessionsLoading(false);
    }
  };

  // 创建新会话
  const createNewSession = async (title?: string) => {
    try {
      const response = await chatAPI.createSession(title);
      setCurrentSession(response);
      setSessions([response, ...sessions]);
      setNewSessionModalVisible(false);
      setNewSessionTitle('');
      message.success('新会话创建成功');
    } catch (error) {
      message.error('创建会话失败');
    }
  };

  // 加载特定会话
  const loadSession = async (sessionId: string) => {
    try {
      const response = await chatAPI.getSession(sessionId);
      setCurrentSession(response);
    } catch (error) {
      message.error('加载会话失败');
    }
  };

  // 删除会话
  const deleteSession = async (sessionId: string) => {
    try {
      await chatAPI.deleteSession(sessionId);
      setSessions(sessions.filter(s => s.id !== sessionId));
      if (currentSession?.id === sessionId) {
        setCurrentSession(null);
      }
      message.success('会话删除成功');
    } catch (error) {
      message.error('删除会话失败');
    }
  };

  // 执行BOSS指令
  const executeBOSSInstructions = async (
    instructions: BOSSInstruction[],
    aiMessage: ChatMessage
  ) => {
    // 防止重复执行：检查是否已经执行过
    if (aiMessage.instructionsExecuted) {
      return;
    }
    
    // 标记为已执行，防止重复调用
    aiMessage.instructionsExecuted = true;
    
    // 检查Extension连接状态
    let isConnected = bossPluginAPI.checkConnection();
    
    // 如果未连接，尝试连接到已打开的BOSS页面
    if (!isConnected) {
      // 检查是否已经显示过检测信息，避免重复
      const detectionMsg = '\n\n🔍 正在检测BOSS页面连接...';
      const errorMsgMarker = '⚠️ **BOSS插件未连接**';
      
      // 获取当前最新的消息内容（从state中获取，确保是最新的）
      setCurrentSession(prev => {
        if (!prev) return prev;
        const newMessages = [...prev.messages];
        const lastMessage = newMessages[newMessages.length - 1];
        if (lastMessage && lastMessage.id === aiMessage.id) {
          // 使用state中的最新内容，确保不会分割JSON
          const currentContent = lastMessage.content || aiMessage.content;
          // 检查是否已经包含检测信息或错误信息，避免重复追加
          if (!currentContent.includes(detectionMsg) && !currentContent.includes(errorMsgMarker)) {
            lastMessage.content = currentContent + detectionMsg;
            // 同步更新aiMessage引用
            aiMessage.content = lastMessage.content;
          }
        }
        return { ...prev, messages: newMessages };
      });
      
      isConnected = await bossPluginAPI.tryConnectToExistingBOSSPage();
    }
    
    // 如果仍然未连接，提示用户并提供自动打开选项
    if (!isConnected) {
      const errorMsg = '\n\n⚠️ **BOSS插件未连接**\n\n' +
        '**解决方案：**\n' +
        '1. 点击下方"打开BOSS页面"按钮（将自动打开并连接）\n' +
        '2. 或手动打开 https://www.zhipin.com 并登录\n' +
        '3. 确保已安装并启用BOSS插件\n' +
        '4. 连接成功后，指令将自动执行\n\n' +
        '💡 提示：您也可以点击浏览器扩展图标，使用插件弹窗进行操作。';
      
      // 确保错误信息追加在消息内容的最后（使用state中的最新内容）
      setCurrentSession(prev => {
        if (!prev) return prev;
        const newMessages = [...prev.messages];
        const lastMessage = newMessages[newMessages.length - 1];
        if (lastMessage && lastMessage.id === aiMessage.id) {
          // 使用state中的最新内容，确保追加在最后
          const currentContent = lastMessage.content || aiMessage.content;
          // 检查是否已经包含错误信息，避免重复追加
          if (!currentContent.includes('⚠️ **BOSS插件未连接**')) {
            const updatedContent = currentContent + errorMsg;
            lastMessage.content = updatedContent;
            // 同步更新aiMessage引用
            aiMessage.content = updatedContent;
          }
        }
        return { ...prev, messages: newMessages };
      });
      
      // 显示带操作按钮的提示
      Modal.confirm({
        title: 'BOSS插件未连接',
        content: '需要先打开BOSS页面并确保插件已安装。是否现在打开BOSS页面？\n\n注意：插件弹窗不需要保持打开状态，content script会自动注入到BOSS页面。',
        okText: '打开BOSS页面',
        cancelText: '稍后',
        onOk: async () => {
          try {
            await bossPluginAPI.openBOSSPage();
            message.success('BOSS页面已打开，正在检测连接...');
            
            // 等待页面加载和content script初始化后，自动重新检测连接并执行指令
            setTimeout(async () => {
              const connected = await bossPluginAPI.tryConnectToExistingBOSSPage();
              if (connected) {
                message.success('BOSS插件连接成功，正在执行指令...');
                // 重新执行指令（重置标志以允许重新执行）
                aiMessage.instructionsExecuted = false;
                await executeBOSSInstructions(instructions, aiMessage);
              } else {
                message.warning('BOSS页面已打开，但插件连接失败。请确保：\n1. 已安装并启用BOSS插件\n2. 已在BOSS页面登录\n3. 刷新BOSS页面后重试');
                Modal.info({
                  title: '连接失败',
                  content: 'BOSS页面已打开，但无法连接到插件。请确保插件已安装并启用，然后刷新BOSS页面或重新发送指令。',
                  okText: '知道了'
                });
              }
            }, 3000); // 等待3秒让content script完全初始化
          } catch (error: any) {
            message.error(error.message || '打开BOSS页面失败');
          }
        }
      });
      
      return;
    }

    for (const instruction of instructions) {
      try {
        let result: any;
        let resultText = '';

        switch (instruction.type) {
          case 'boss_search':
            if (!instruction.params.keywords) {
              resultText = '\n\n❌ 搜索失败: 缺少搜索关键词';
              break;
            }
            result = await bossPluginAPI.searchCandidates(
              instruction.params.keywords,
              instruction.params.filters,
              instruction.params.limit || 10
            );
            resultText = `\n\n✅ 搜索完成，找到 ${result.length} 个候选人`;
            if (result.length > 0) {
              resultText += `\n前3个结果：\n${result.slice(0, 3).map((c: any, i: number) => 
                `${i + 1}. ${c.name || '未知'} - ${c.title || '未知职位'}`
              ).join('\n')}`;
            }
            break;

          case 'boss_get_messages':
            result = await bossPluginAPI.getUnreadMessages();
            resultText = `\n\n✅ 获取到 ${result.length} 条未读消息`;
            if (result.length > 0) {
              resultText += `\n前3条消息：\n${result.slice(0, 3).map((m: any, i: number) => 
                `${i + 1}. ${m.sender || '未知'} - ${m.content?.substring(0, 50) || '无内容'}...`
              ).join('\n')}`;
            }
            break;

          case 'boss_send_message':
            if (!instruction.params.resumeId || !instruction.params.message) {
              resultText = '\n\n❌ 发送消息失败: 缺少简历ID或消息内容';
              break;
            }
            result = await bossPluginAPI.sendMessage(
              instruction.params.resumeId,
              instruction.params.message
            );
            resultText = result 
              ? '\n\n✅ 消息发送成功' 
              : '\n\n❌ 消息发送失败';
            break;

          default:
            resultText = `\n\n⚠️ 未知指令类型: ${instruction.type}`;
        }

        aiMessage.content += resultText;
        
        // 更新消息显示
        setCurrentSession(prev => {
          if (!prev) return prev;
          const newMessages = [...prev.messages];
          const lastMessage = newMessages[newMessages.length - 1];
          if (lastMessage && lastMessage.id === aiMessage.id) {
            lastMessage.content = aiMessage.content;
          }
          return { ...prev, messages: newMessages };
        });
      } catch (error: any) {
        const errorMsg = `\n\n❌ 执行失败: ${error.message || '未知错误'}`;
        aiMessage.content += errorMsg;
        setCurrentSession(prev => {
          if (!prev) return prev;
          const newMessages = [...prev.messages];
          const lastMessage = newMessages[newMessages.length - 1];
          if (lastMessage && lastMessage.id === aiMessage.id) {
            lastMessage.content = aiMessage.content;
          }
          return { ...prev, messages: newMessages };
        });
        console.error('执行BOSS指令失败:', error);
      }
    }
  };

  // 发送消息
  const sendMessage = async () => {
    if (!inputValue.trim() || !currentSession) return;

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: inputValue.trim(),
      timestamp: new Date().toISOString()
    };

    // 添加用户消息到当前会话
    const updatedSession = {
      ...currentSession,
      messages: [...currentSession.messages, userMessage]
    };
    setCurrentSession(updatedSession);
    setInputValue('');

    setStreaming(true);
    let reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
    try {
      // 使用流式API
      const stream = await chatAPI.streamMessage(currentSession.id, inputValue.trim());
      reader = stream.getReader();
      const decoder = new TextDecoder();

      let aiMessage: ChatMessage = {
        id: Date.now().toString() + '_ai',
        role: 'assistant',
        content: '',
        timestamp: new Date().toISOString(),
        instructionsExecuted: false
      };

      // 添加空的AI消息
      const sessionWithEmptyAI = {
        ...updatedSession,
        messages: [...updatedSession.messages, aiMessage]
      };
      setCurrentSession(sessionWithEmptyAI);

      let hasError = false;
      while (true) {
        let readResult;
        try {
          readResult = await reader.read();
        } catch (readError) {
          // 读取错误，可能是连接中断
          console.error('读取流式响应失败:', readError);
          hasError = true;
          break;
        }
        
        const { done, value } = readResult;
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              if (data.type === 'chunk') {
                aiMessage.content += data.content;
                setCurrentSession(prev => {
                  if (!prev) return prev;
                  const newMessages = [...prev.messages];
                  const lastMessage = newMessages[newMessages.length - 1];
                  if (lastMessage && lastMessage.role === 'assistant') {
                    // 流式过程中保持原始内容，不替换
                    // 替换将在流式完成后统一进行
                    lastMessage.content = aiMessage.content;
                  }
                  return { ...prev, messages: newMessages };
                });
                // 移除流式过程中的指令检查，避免在流式过程中插入错误信息导致内容被分割
                // 指令检查将在流式完成后统一执行（见 data.type === 'end' 的处理）
              } else if (data.type === 'instruction') {
                // 直接接收到的指令（如果后端支持）
                if (data.instructions && Array.isArray(data.instructions) && !aiMessage.instructionsExecuted) {
                  executeBOSSInstructions(data.instructions, aiMessage);
                  aiMessage.instructionsExecuted = true;
                }
              } else if (data.type === 'end') {
                aiMessage.id = data.message_id;
                setStreaming(false);
                
                // AI回答完成，检查是否有未执行的指令
                // 先使用快速检查，避免误判RAG查询为BOSS操作
                if (!aiMessage.instructionsExecuted) {
                  // 快速检查是否可能包含指令（避免误判）
                  if (BOSSInstructionParser.mightContainInstructions(aiMessage.content)) {
                    // 先解析指令（从原始内容中解析，因为可能已经被替换）
                    // 如果已经被替换，parseInstructions会从友好文本中尝试解析，但更可靠的是从原始内容解析
                    // 为了确保能解析到指令，我们需要在替换前解析
                    const instructions = BOSSInstructionParser.parseInstructions(aiMessage.content);
                    if (instructions.length > 0) {
                      // 将JSON指令替换为友好提示
                      const friendlyContent = BOSSInstructionParser.replaceInstructionsWithFriendlyText(aiMessage.content);
                      aiMessage.content = friendlyContent;
                      
                      // 更新UI显示
                      setCurrentSession(prev => {
                        if (!prev) return prev;
                        const newMessages = [...prev.messages];
                        const lastMessage = newMessages[newMessages.length - 1];
                        if (lastMessage && lastMessage.id === aiMessage.id) {
                          lastMessage.content = friendlyContent;
                        }
                        return { ...prev, messages: newMessages };
                      });
                      
                      // 执行指令（使用解析到的指令）
                      await executeBOSSInstructions(instructions, aiMessage);
                      aiMessage.instructionsExecuted = true;
                    }
                  }
                }
                return; // 正常结束，退出函数
              } else if (data.type === 'error') {
                message.error(data.content || '生成回答时出现错误');
                setStreaming(false);
                hasError = true;
                // 如果已经有部分内容，保留它
                if (!aiMessage.content) {
                  aiMessage.content = data.content || '生成回答时出现错误';
                  setCurrentSession(prev => {
                    if (!prev) return prev;
                    const newMessages = [...prev.messages];
                    const lastMessage = newMessages[newMessages.length - 1];
                    if (lastMessage && lastMessage.role === 'assistant') {
                      lastMessage.content = aiMessage.content;
                    }
                    return { ...prev, messages: newMessages };
                  });
                }
                return; // 错误结束，退出函数
              }
            } catch (e) {
              // 忽略解析错误，继续处理
              console.warn('解析流式数据失败:', e);
            }
          }
        }
      }
      
      // 如果循环结束但没有收到end标记，可能是连接中断
      if (!hasError) {
        setStreaming(false);
        if (!aiMessage.content) {
          // 如果没有任何内容，添加错误提示
          aiMessage.content = '连接中断，请重试';
          setCurrentSession(prev => {
            if (!prev) return prev;
            const newMessages = [...prev.messages];
            const lastMessage = newMessages[newMessages.length - 1];
            if (lastMessage && lastMessage.role === 'assistant') {
              lastMessage.content = aiMessage.content;
            }
            return { ...prev, messages: newMessages };
          });
        }
      }
    } catch (error: any) {
      console.error('发送消息失败:', error);
      message.error(error.message || '发送消息失败，请重试');
      setStreaming(false);
      
      // 确保错误消息显示在UI中
      setCurrentSession(prev => {
        if (!prev) return prev;
        const newMessages = [...prev.messages];
        const lastMessage = newMessages[newMessages.length - 1];
        if (lastMessage && lastMessage.role === 'assistant' && !lastMessage.content) {
          lastMessage.content = '发送消息失败，请重试';
        }
        return { ...prev, messages: newMessages };
      });
    } finally {
      // 确保streaming状态被重置
      setStreaming(false);
      // 释放reader资源
      if (reader) {
        try {
          reader.releaseLock();
        } catch (e) {
          // 忽略释放错误
        }
      }
    }
  };

  // 处理回车发送
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // 组件挂载时加载会话列表
  useEffect(() => {
    loadSessions();
  }, []);

  // 渲染消息
  const renderMessage = (msg: ChatMessage) => (
    <div
      key={msg.id}
      style={{
        display: 'flex',
        justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
        marginBottom: 16,
        alignItems: 'flex-start'
      }}
    >
      <div
        style={{
          maxWidth: '70%',
          display: 'flex',
          flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
          alignItems: 'flex-start',
          gap: 8
        }}
      >
        <Avatar
          icon={msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
          style={{
            backgroundColor: msg.role === 'user' ? '#1890ff' : '#52c41a',
            flexShrink: 0
          }}
        />
        <div
          style={{
            background: msg.role === 'user' ? '#1890ff' : '#f0f0f0',
            color: msg.role === 'user' ? 'white' : 'black',
            padding: '12px 16px',
            borderRadius: 12,
            wordBreak: 'break-word',
            whiteSpace: 'pre-wrap'
          }}
        >
          <div>{msg.content}</div>
          {msg.sources && msg.sources.length > 0 && (
            <div style={{ marginTop: 8, fontSize: '12px', opacity: 0.8 }}>
              <Text type="secondary">参考来源:</Text>
              {msg.sources.slice(0, 3).map((source, index) => (
                <Tag key={index} style={{ marginLeft: 4, fontSize: '12px' }}>
                  {source.title}
                </Tag>
              ))}
            </div>
          )}
          {msg.boss_operation && msg.boss_operation.success && (
            <div style={{ marginTop: 8, padding: 8, background: '#f0f5ff', borderRadius: 4 }}>
              <Text strong>操作结果:</Text>
              {msg.boss_operation.operation === 'search_candidates' && (
                <div>找到 {msg.boss_operation.candidates?.length || 0} 个候选人</div>
              )}
              {msg.boss_operation.operation === 'get_messages' && (
                <div>未读消息 {msg.boss_operation.messages?.length || 0} 条</div>
              )}
              {msg.boss_operation.operation === 'reply_messages' && (
                <div>已回复 {msg.boss_operation.replied_count || 0} 条消息</div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <Layout style={{ height: '100vh' }}>
      {/* 左侧会话列表 */}
      <Sider width={300} style={{ background: '#fff', borderRight: '1px solid #f0f0f0' }}>
        <div style={{ padding: 16, borderBottom: '1px solid #f0f0f0' }}>
          <Space>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => setNewSessionModalVisible(true)}
              block
            >
              新建对话
            </Button>
          </Space>
        </div>
        
        <div style={{ padding: 16 }}>
          <Title level={5}>对话历史</Title>
          <Spin spinning={sessionsLoading}>
            {sessions.length === 0 ? (
              <Empty description="暂无对话记录" />
            ) : (
              <List
                dataSource={sessions}
                renderItem={(session) => (
                  <List.Item
                    style={{
                      cursor: 'pointer',
                      padding: '8px 12px',
                      borderRadius: 6,
                      backgroundColor: currentSession?.id === session.id ? '#e6f7ff' : 'transparent',
                      border: currentSession?.id === session.id ? '1px solid #91d5ff' : '1px solid transparent'
                    }}
                    onClick={() => loadSession(session.id)}
                    actions={[
                      <Popconfirm
                        title="确定删除这个对话吗？"
                        onConfirm={() => deleteSession(session.id)}
                        okText="确定"
                        cancelText="取消"
                      >
                        <Button
                          type="text"
                          icon={<DeleteOutlined />}
                          size="small"
                          danger
                        />
                      </Popconfirm>
                    ]}
                  >
                    <List.Item.Meta
                      avatar={<MessageOutlined />}
                      title={
                        <Text ellipsis style={{ maxWidth: 180 }}>
                          {session.title}
                        </Text>
                      }
                      description={
                        <Text type="secondary" style={{ fontSize: '12px' }}>
                          {new Date(session.updated_at || session.created_at).toLocaleString()}
                        </Text>
                      }
                    />
                  </List.Item>
                )}
              />
            )}
          </Spin>
        </div>
      </Sider>

      {/* 右侧对话区域 */}
      <Content style={{ display: 'flex', flexDirection: 'column' }}>
        {currentSession ? (
          <>
            {/* 对话头部 */}
            <div style={{ padding: 16, borderBottom: '1px solid #f0f0f0', background: '#fff' }}>
              <Space>
                <RobotOutlined style={{ color: '#1890ff' }} />
                <Title level={4} style={{ margin: 0 }}>
                  {currentSession.title}
                </Title>
                <Tag color="blue">智能问答</Tag>
              </Space>
            </div>

            {/* 消息列表 */}
            <div
              style={{
                flex: 1,
                padding: 16,
                overflowY: 'auto',
                background: '#fafafa'
              }}
            >
              {currentSession.messages.length === 0 ? (
                <div style={{ textAlign: 'center', padding: '40px 0' }}>
                  <RobotOutlined style={{ fontSize: '48px', color: '#d9d9d9' }} />
                  <Title level={4} type="secondary" style={{ marginTop: 16 }}>
                    开始智能对话
                  </Title>
                  <Text type="secondary">
                    基于简历内容，我可以帮您分析候选人、回答招聘相关问题
                  </Text>
                </div>
              ) : (
                currentSession.messages.map(renderMessage)
              )}
              {streaming && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 16 }}>
                  <Avatar icon={<RobotOutlined />} style={{ backgroundColor: '#52c41a' }} />
                  <div style={{ background: '#f0f0f0', padding: '12px 16px', borderRadius: 12 }}>
                    <Spin size="small" />
                    <Text style={{ marginLeft: 8 }}>AI正在思考...</Text>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* 输入区域 */}
            <div style={{ padding: 16, borderTop: '1px solid #f0f0f0', background: '#fff' }}>
              <Space.Compact style={{ width: '100%' }}>
                <TextArea
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="输入您的问题，如：有哪些Python开发经验的候选人？"
                  autoSize={{ minRows: 1, maxRows: 4 }}
                  disabled={streaming}
                  style={{ flex: 1 }}
                />
                <Button
                  type="primary"
                  icon={<SendOutlined />}
                  onClick={sendMessage}
                  loading={streaming}
                  disabled={!inputValue.trim()}
                  style={{ height: 'auto' }}
                >
                  发送
                </Button>
              </Space.Compact>
              <div style={{ marginTop: 8, fontSize: '12px', color: '#999' }}>
                按 Enter 发送，Shift + Enter 换行
              </div>
            </div>
          </>
        ) : (
          <div style={{ 
            display: 'flex', 
            alignItems: 'center', 
            justifyContent: 'center', 
            height: '100%',
            flexDirection: 'column'
          }}>
            <MessageOutlined style={{ fontSize: '64px', color: '#d9d9d9', marginBottom: 16 }} />
            <Title level={3} type="secondary">选择或创建对话</Title>
            <Text type="secondary">开始与AI助手进行智能对话</Text>
          </div>
        )}
      </Content>

      {/* 新建会话模态框 */}
      <Modal
        title="新建对话"
        open={newSessionModalVisible}
        onOk={() => createNewSession(newSessionTitle || undefined)}
        onCancel={() => {
          setNewSessionModalVisible(false);
          setNewSessionTitle('');
        }}
        okText="创建"
        cancelText="取消"
      >
        <Input
          placeholder="输入对话标题（可选）"
          value={newSessionTitle}
          onChange={(e) => setNewSessionTitle(e.target.value)}
          onPressEnter={() => createNewSession(newSessionTitle || undefined)}
        />
      </Modal>
    </Layout>
  );
};

export default ChatPage;