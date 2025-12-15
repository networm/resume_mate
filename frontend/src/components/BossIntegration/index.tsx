/**
 * BOSS集成组件
 * 提供BOSS页面的集成和控制功能
 */

import React, { useState, useEffect } from 'react';
import { bossPluginAPI } from '../../services/bossPluginAPI';
import { CandidateInfo, MessageInfo } from '../../shared/types/boss';

interface BossIntegrationProps {
    onSearchResult?: (candidates: CandidateInfo[]) => void;
    onMessagesReceived?: (messages: MessageInfo[]) => void;
}

export const BossIntegration: React.FC<BossIntegrationProps> = ({
    onSearchResult,
    onMessagesReceived
}) => {
    const [isConnected, setIsConnected] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const [searchKeywords, setSearchKeywords] = useState('');
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        // 检查连接状态
        checkConnection();
        
        // 定期检查连接状态
        const interval = setInterval(checkConnection, 5000);
        return () => clearInterval(interval);
    }, []);

    /**
     * 检查连接状态
     */
    const checkConnection = () => {
        const connected = bossPluginAPI.checkConnection();
        setIsConnected(connected);
    };

    /**
     * 打开BOSS页面
     */
    const handleOpenBoss = async () => {
        try {
            setIsLoading(true);
            setError(null);
            await bossPluginAPI.openBOSSPage();
            setIsConnected(true);
        } catch (error: any) {
            setError(error.message || '打开BOSS页面失败');
            setIsConnected(false);
        } finally {
            setIsLoading(false);
        }
    };

    /**
     * 搜索候选人
     */
    const handleSearch = async () => {
        if (!searchKeywords.trim()) {
            setError('请输入搜索关键词');
            return;
        }

        try {
            setIsLoading(true);
            setError(null);
            
            const candidates = await bossPluginAPI.searchCandidates(searchKeywords);
            
            if (onSearchResult) {
                onSearchResult(candidates);
            }
            
            alert(`找到 ${candidates.length} 个候选人`);
        } catch (error: any) {
            setError(error.message || '搜索失败');
        } finally {
            setIsLoading(false);
        }
    };

    /**
     * 获取未读消息
     */
    const handleGetMessages = async () => {
        try {
            setIsLoading(true);
            setError(null);
            
            const messages = await bossPluginAPI.getUnreadMessages();
            
            if (onMessagesReceived) {
                onMessagesReceived(messages);
            }
            
            alert(`找到 ${messages.length} 条未读消息`);
        } catch (error: any) {
            setError(error.message || '获取消息失败');
        } finally {
            setIsLoading(false);
        }
    };

    /**
     * 关闭BOSS页面
     */
    const handleCloseBoss = () => {
        bossPluginAPI.closeBOSSPage();
        setIsConnected(false);
    };

    return (
        <div className="boss-integration" style={{
            padding: '20px',
            border: '1px solid #d9d9d9',
            borderRadius: '8px',
            background: '#fff'
        }}>
            <h3 style={{ marginTop: 0, color: '#1890ff' }}>
                🚀 BOSS智能招聘助手
            </h3>

            {/* 连接状态 */}
            <div style={{
                marginBottom: '16px',
                padding: '12px',
                background: isConnected ? '#f6ffed' : '#fff7e6',
                border: `1px solid ${isConnected ? '#b7eb8f' : '#ffd591'}`,
                borderRadius: '4px'
            }}>
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between'
                }}>
                    <span>
                        <strong>连接状态:</strong>{' '}
                        <span style={{ color: isConnected ? '#52c41a' : '#faad14' }}>
                            {isConnected ? '✅ 已连接' : '⏳ 未连接'}
                        </span>
                    </span>
                    {isConnected && (
                        <button
                            onClick={handleCloseBoss}
                            style={{
                                padding: '4px 8px',
                                background: '#ff4d4f',
                                color: 'white',
                                border: 'none',
                                borderRadius: '4px',
                                cursor: 'pointer',
                                fontSize: '12px'
                            }}
                        >
                            关闭BOSS页面
                        </button>
                    )}
                </div>
            </div>

            {/* 错误提示 */}
            {error && (
                <div style={{
                    marginBottom: '16px',
                    padding: '12px',
                    background: '#fff2f0',
                    border: '1px solid #ffccc7',
                    borderRadius: '4px',
                    color: '#cf1322'
                }}>
                    ⚠️ {error}
                </div>
            )}

            {/* 操作按钮 */}
            {!isConnected ? (
                <button
                    onClick={handleOpenBoss}
                    disabled={isLoading}
                    style={{
                        width: '100%',
                        padding: '12px',
                        background: '#1890ff',
                        color: 'white',
                        border: 'none',
                        borderRadius: '4px',
                        cursor: isLoading ? 'not-allowed' : 'pointer',
                        fontSize: '14px',
                        fontWeight: 'bold'
                    }}
                >
                    {isLoading ? '打开中...' : '打开BOSS页面'}
                </button>
            ) : (
                <div>
                    {/* 搜索功能 */}
                    <div style={{ marginBottom: '16px' }}>
                        <input
                            type="text"
                            value={searchKeywords}
                            onChange={(e) => setSearchKeywords(e.target.value)}
                            placeholder="输入搜索关键词，如：Python工程师"
                            style={{
                                width: '100%',
                                padding: '8px 12px',
                                border: '1px solid #d9d9d9',
                                borderRadius: '4px',
                                fontSize: '14px',
                                marginBottom: '8px'
                            }}
                            onKeyPress={(e) => {
                                if (e.key === 'Enter') {
                                    handleSearch();
                                }
                            }}
                        />
                        <button
                            onClick={handleSearch}
                            disabled={isLoading || !searchKeywords.trim()}
                            style={{
                                width: '100%',
                                padding: '8px 16px',
                                background: '#1890ff',
                                color: 'white',
                                border: 'none',
                                borderRadius: '4px',
                                cursor: isLoading ? 'not-allowed' : 'pointer',
                                fontSize: '14px'
                            }}
                        >
                            {isLoading ? '搜索中...' : '搜索候选人'}
                        </button>
                    </div>

                    {/* 消息功能 */}
                    <button
                        onClick={handleGetMessages}
                        disabled={isLoading}
                        style={{
                            width: '100%',
                            padding: '8px 16px',
                            background: '#52c41a',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: isLoading ? 'not-allowed' : 'pointer',
                            fontSize: '14px',
                            marginBottom: '8px'
                        }}
                    >
                        {isLoading ? '获取中...' : '获取未读消息'}
                    </button>
                </div>
            )}

            {/* 使用说明 */}
            <div style={{
                marginTop: '16px',
                padding: '12px',
                background: '#f5f5f5',
                borderRadius: '4px',
                fontSize: '12px',
                color: '#666'
            }}>
                <strong>使用说明：</strong>
                <ol style={{ margin: '8px 0 0 0', paddingLeft: '20px' }}>
                    <li>点击"打开BOSS页面"在新窗口打开BOSS直聘</li>
                    <li>在BOSS页面中手动登录您的账号</li>
                    <li>返回此页面，使用搜索和消息功能</li>
                    <li>所有操作将在BOSS页面中实时执行</li>
                </ol>
            </div>
        </div>
    );
};

export default BossIntegration;

