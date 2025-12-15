/**
 * BOSS插件弹窗界面
 */

import React, { useState, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { BOSSCommand, BOSSResponse, PluginStatus } from '@shared/types/boss';
import { generateMessageId } from '@shared/utils';

// 全局错误处理
window.addEventListener('error', (event) => {
    console.error('[Popup] 全局错误:', {
        message: event.message,
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
        error: event.error,
        stack: event.error?.stack
    });
});

window.addEventListener('unhandledrejection', (event) => {
    console.error('[Popup] 未处理的Promise拒绝:', {
        reason: event.reason,
        promise: event.promise
    });
});

const Popup: React.FC = () => {
    const [status, setStatus] = useState<PluginStatus>({
        isConnected: false,
        isLoggedIn: false,
        currentPage: ''
    });
    // 为每个按钮创建独立的加载状态
    const [loadingStates, setLoadingStates] = useState({
        search: false,
        getMessages: false
    });

    useEffect(() => {
        checkStatus();
        // 每5秒检查一次状态
        const interval = setInterval(checkStatus, 5000);
        return () => clearInterval(interval);
    }, []);

    /**
     * 检查content script是否已加载
     */
    const checkContentScriptLoaded = async (tabId: number): Promise<boolean> => {
        try {
            // 尝试发送一个简单的ping消息，设置较短的超时
            const response = await Promise.race([
                chrome.tabs.sendMessage(tabId, {
                    source: 'resume-mate-extension',
                    command: { type: 'ping', params: {} }
                } as any),
                new Promise((_, reject) => setTimeout(() => reject(new Error('Timeout')), 1000))
            ]);
            return !!response;
        } catch (error: any) {
            // 如果错误是"接收端不存在"，说明content script未加载
            if (error.message?.includes('Receiving end does not exist') || 
                error.message?.includes('Timeout')) {
                return false;
            }
            // 其他错误也认为未加载
            return false;
        }
    };

    /**
     * 注入content script（如果需要）
     */
    const injectContentScript = async (tabId: number): Promise<boolean> => {
        try {
            await chrome.scripting.executeScript({
                target: { tabId },
                files: ['content-script.js']
            });
            console.log('[Popup] Content script注入成功，等待初始化...');
            // 等待content script初始化
            await new Promise(resolve => setTimeout(resolve, 800));
            return true;
        } catch (error: any) {
            console.error('[Popup] 注入content script失败:', error);
            return false;
        }
    };

    /**
     * 检查状态
     */
    const checkStatus = async () => {
        try {
            // 获取当前标签页
            const currentTabs = await chrome.tabs.query({ active: true, currentWindow: true });
            const currentTab = currentTabs[0];
            
            // 检查是否有任何BOSS标签页打开
            const bossTabs = await chrome.tabs.query({ url: '*://*.zhipin.com/*' });
            const hasBossTab = bossTabs.length > 0;
            
            // 检查当前标签页是否是BOSS页面
            const isCurrentBossPage = currentTab?.url?.includes('zhipin.com');

            if (isCurrentBossPage && currentTab?.id) {
                // 在BOSS页面上
                setStatus(prev => ({
                    ...prev,
                    isConnected: true,
                    currentPage: currentTab.url || ''
                }));

                // 检查content script是否已加载
                const isContentScriptLoaded = await checkContentScriptLoaded(currentTab.id);
                
                if (!isContentScriptLoaded) {
                    console.log('[Popup] Content script未加载，尝试注入...');
                    const injected = await injectContentScript(currentTab.id);
                    if (!injected) {
                        console.warn('[Popup] 无法注入content script，请刷新BOSS页面后重试');
                        setStatus(prev => ({
                            ...prev,
                            isLoggedIn: false
                        }));
                        return;
                    }
                    // 注入后再次检查
                    const isLoadedAfterInjection = await checkContentScriptLoaded(currentTab.id);
                    if (!isLoadedAfterInjection) {
                        console.warn('[Popup] Content script注入后仍未响应，请刷新页面');
                        setStatus(prev => ({
                            ...prev,
                            isLoggedIn: false
                        }));
                        return;
                    }
                }

                // 检查是否登录
                try {
                    console.log('[Popup] 发送 check_login_status 命令到标签页:', currentTab.id);
                    const response = await chrome.tabs.sendMessage(currentTab.id, {
                        source: 'resume-mate-extension',
                        command: {
                            type: 'check_login_status',
                            params: {}
                        }
                    } as any);
                    
                    console.log('[Popup] 收到响应:', {
                        response,
                        hasResponse: !!response,
                        success: response?.success,
                        data: response?.data,
                        error: response?.error
                    });
                    
                    setStatus(prev => ({
                        ...prev,
                        isLoggedIn: response?.success && response?.data === true
                    }));
                } catch (error: any) {
                    // 如果仍然无法发送消息，记录错误
                    console.error('[Popup] 无法检查登录状态:', error);
                    console.error('[Popup] 错误详情:', {
                        message: error.message,
                        stack: error.stack,
                        name: error.name
                    });
                    setStatus(prev => ({
                        ...prev,
                        isLoggedIn: false
                    }));
                }
            } else if (hasBossTab) {
                // 有BOSS标签页打开，但当前不在BOSS页面
                setStatus(prev => ({
                    ...prev,
                    isConnected: true,
                    currentPage: bossTabs[0].url || 'BOSS页面已打开'
                }));
            } else {
                // 没有BOSS标签页打开
                setStatus(prev => ({
                    ...prev,
                    isConnected: false,
                    currentPage: '',
                    isLoggedIn: false
                }));
            }
        } catch (error) {
            console.error('检查状态失败:', error);
            setStatus(prev => ({
                ...prev,
                isConnected: false,
                currentPage: ''
            }));
        }
    };

    /**
     * 执行命令
     */
    const executeCommand = async (command: BOSSCommand, loadingKey?: 'search' | 'getMessages'): Promise<BOSSResponse> => {
        // 设置对应按钮的加载状态
        if (loadingKey) {
            setLoadingStates(prev => ({ ...prev, [loadingKey]: true }));
        }
        
        try {
            const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
            const currentTab = tabs[0];

            if (!currentTab?.id || !currentTab.url?.includes('zhipin.com')) {
                throw new Error('请在BOSS直聘页面上使用此插件');
            }

            const messageId = generateMessageId();
            const commandWithId = { ...command, messageId };

            const response = await chrome.tabs.sendMessage(currentTab.id, {
                source: 'resume-mate-extension',
                command: commandWithId
            } as any);

            return response as BOSSResponse;
        } catch (error: any) {
            return {
                success: false,
                error: error.message || '执行命令失败'
            };
        } finally {
            // 清除对应按钮的加载状态
            if (loadingKey) {
                setLoadingStates(prev => ({ ...prev, [loadingKey]: false }));
            }
        }
    };

    /**
     * 打开BOSS页面
     */
    const openBOSSPage = () => {
        chrome.tabs.create({
            url: 'https://www.zhipin.com'
        });
    };

    /**
     * 搜索候选人
     */
    const handleSearch = async () => {
        const keywords = prompt('请输入搜索关键词:');
        if (!keywords) return;

        const response = await executeCommand({
            type: 'search_candidates',
            params: { keywords }
        }, 'search');

        if (response.success) {
            alert(`找到 ${response.data?.length || 0} 个候选人`);
        } else {
            alert(`搜索失败: ${response.error}`);
        }
    };

    /**
     * 获取未读消息
     */
    const handleGetMessages = async () => {
        const response = await executeCommand({
            type: 'get_unread_messages',
            params: {}
        }, 'getMessages');

        if (response.success) {
            // 确保 data 是数组，处理可能的 undefined 情况
            const messages = Array.isArray(response.data) ? response.data : [];
            const messageCount = messages.length;
            alert(`找到 ${messageCount} 条未读消息`);
        } else {
            alert(`获取消息失败: ${response.error}`);
        }
    };

    return (
        <div style={{
            width: '300px',
            padding: '16px',
            fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        }}>
            <h2 style={{ margin: '0 0 16px 0', fontSize: '18px', color: '#1890ff' }}>
                🚀 智能招聘助手
            </h2>

            <div style={{
                padding: '12px',
                background: '#f5f5f5',
                borderRadius: '4px',
                marginBottom: '16px',
                fontSize: '12px'
            }}>
                <div style={{ marginBottom: '8px' }}>
                    <strong>连接状态:</strong>{' '}
                    <span style={{ color: status.isConnected ? '#52c41a' : '#faad14' }}>
                        {status.isConnected ? '✅ 已连接' : '⏳ 未连接'}
                    </span>
                </div>
                {status.isLoggedIn && (
                    <div style={{ marginBottom: '8px' }}>
                        <strong>登录状态:</strong>{' '}
                        <span style={{ color: '#52c41a' }}>✅ 已登录</span>
                    </div>
                )}
                {status.currentPage && (
                    <div style={{ fontSize: '11px', color: '#666', wordBreak: 'break-all' }}>
                        {status.currentPage}
                    </div>
                )}
            </div>

            {!status.isConnected ? (
                <div>
                    <button
                        onClick={openBOSSPage}
                        style={{
                            width: '100%',
                            padding: '8px 16px',
                            background: '#1890ff',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '14px',
                            marginBottom: '8px'
                        }}
                    >
                        打开BOSS页面
                    </button>
                    <div style={{
                        padding: '8px',
                        background: '#fff7e6',
                        border: '1px solid #ffd591',
                        borderRadius: '4px',
                        fontSize: '12px',
                        color: '#d46b08',
                        marginTop: '8px'
                    }}>
                        💡 提示：请在BOSS直聘页面上打开此插件，或点击上方按钮打开BOSS页面
                    </div>
                </div>
            ) : status.currentPage && !status.currentPage.includes('zhipin.com') ? (
                <div>
                    <div style={{
                        padding: '8px',
                        background: '#e6f7ff',
                        border: '1px solid #91d5ff',
                        borderRadius: '4px',
                        fontSize: '12px',
                        color: '#0958d9',
                        marginBottom: '8px'
                    }}>
                        ℹ️ BOSS页面已打开，请切换到BOSS页面标签使用插件功能
                    </div>
                    <button
                        onClick={async () => {
                            // 切换到BOSS标签页
                            const bossTabs = await chrome.tabs.query({ url: '*://*.zhipin.com/*' });
                            if (bossTabs.length > 0 && bossTabs[0].id) {
                                chrome.tabs.update(bossTabs[0].id, { active: true });
                                window.close(); // 关闭弹窗
                            }
                        }}
                        style={{
                            width: '100%',
                            padding: '8px 16px',
                            background: '#1890ff',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '14px'
                        }}
                    >
                        切换到BOSS页面
                    </button>
                </div>
            ) : (
                <>
                    <button
                        onClick={handleSearch}
                        disabled={loadingStates.search || !status.isLoggedIn}
                        style={{
                            width: '100%',
                            padding: '8px 16px',
                            background: status.isLoggedIn && !loadingStates.search ? '#1890ff' : '#d9d9d9',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: status.isLoggedIn && !loadingStates.search ? 'pointer' : 'not-allowed',
                            fontSize: '14px',
                            marginBottom: '8px'
                        }}
                    >
                        {loadingStates.search ? '执行中...' : '搜索候选人'}
                    </button>

                    <button
                        onClick={handleGetMessages}
                        disabled={loadingStates.getMessages || !status.isLoggedIn}
                        style={{
                            width: '100%',
                            padding: '8px 16px',
                            background: status.isLoggedIn && !loadingStates.getMessages ? '#1890ff' : '#d9d9d9',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: status.isLoggedIn && !loadingStates.getMessages ? 'pointer' : 'not-allowed',
                            fontSize: '14px'
                        }}
                    >
                        {loadingStates.getMessages ? '执行中...' : '获取未读消息'}
                    </button>
                </>
            )}

            {!status.isLoggedIn && status.isConnected && (
                <div style={{
                    marginTop: '12px',
                    padding: '8px',
                    background: '#fff7e6',
                    border: '1px solid #ffd591',
                    borderRadius: '4px',
                    fontSize: '12px',
                    color: '#d46b08'
                }}>
                    ⚠️ 请在BOSS页面上登录后使用此功能
                </div>
            )}
        </div>
    );
};

// 初始化React应用
function initPopup() {
    const container = document.getElementById('popup-root');
    if (container) {
        try {
            const root = createRoot(container);
            root.render(<Popup />);
        } catch (error) {
            console.error('[Popup] React初始化失败:', error);
        }
    } else {
        console.error('[Popup] 找不到 popup-root 元素');
    }
}

// 确保DOM加载完成后再初始化
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initPopup);
} else {
    // DOM已经加载完成，直接初始化
    initPopup();
}

export default Popup;

