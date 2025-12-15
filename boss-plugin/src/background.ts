/**
 * BOSS插件后台服务
 * 处理扩展级别的通信和状态管理
 */

import { PageMessage, BOSSCommand, BOSSResponse } from '@shared/types/boss';

// 全局错误处理
self.addEventListener('error', (event: ErrorEvent) => {
    console.error('[Background] 全局错误:', {
        message: event.message,
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
        error: event.error,
        stack: event.error?.stack
    });
});

self.addEventListener('unhandledrejection', (event: PromiseRejectionEvent) => {
    console.error('[Background] 未处理的Promise拒绝:', {
        reason: event.reason,
        promise: event.promise
    });
});

class BackgroundService {
    private isInitialized: boolean = false;
    private connections: Map<number, chrome.runtime.Port> = new Map();

    constructor() {
        this.initialize();
    }

    /**
     * 初始化后台服务
     */
    private initialize(): void {
        // 监听扩展安装
        chrome.runtime.onInstalled.addListener((details) => {
            if (details.reason === 'install') {
                console.log('BOSS插件已安装');
                this.openWelcomePage();
            } else if (details.reason === 'update') {
                console.log('BOSS插件已更新');
            }
        });

        // 监听来自content script的消息
        chrome.runtime.onMessage.addListener(
            (message: PageMessage, sender, sendResponse) => {
                this.handleMessage(message, sender, sendResponse);
                return true; // 保持消息通道开放
            }
        );

        // 监听连接
        chrome.runtime.onConnect.addListener((port) => {
            console.log('新的连接:', port.name);
            this.connections.set(port.sender?.tab?.id || 0, port);

            port.onDisconnect.addListener(() => {
                const tabId = Array.from(this.connections.entries())
                    .find(([_, p]) => p === port)?.[0];
                if (tabId) {
                    this.connections.delete(tabId);
                }
            });
        });

        this.isInitialized = true;
        console.log('BOSS插件后台服务已初始化');
    }

    /**
     * 处理消息
     */
    private handleMessage(
        message: PageMessage,
        sender: chrome.runtime.MessageSender,
        sendResponse: (response?: any) => void
    ): void {
        try {
            // 检查是否是导航请求（来自content script的特殊请求）
            if (message.source === 'boss-plugin' && message.command?.type === 'navigate') {
                // 处理导航请求
                this.handleNavigate(message, sender, sendResponse);
                return; // 已经在handleNavigate中处理了sendResponse
            }
            
            if (message.source === 'boss-plugin') {
                // 来自BOSS页面的消息，转发到popup或其他地方
                this.broadcastMessage(message);
                sendResponse({ success: true });
            } else if (message.source === 'resume-mate-system') {
                // 来自主系统的消息，转发到BOSS页面
                this.sendToBossPage(message.command, sender.tab?.id);
                sendResponse({ success: true });
            }
        } catch (error: any) {
            console.error('处理消息失败:', error);
            sendResponse({ success: false, error: error.message });
        }
    }

    /**
     * 处理导航请求（方案1：在Background Script中处理导航）
     * 这样可以避免content script重新加载导致的消息通道关闭问题
     */
    private handleNavigate(
        message: PageMessage,
        sender: chrome.runtime.MessageSender,
        sendResponse: (response?: any) => void
    ): void {
        const tabId = sender.tab?.id;
        if (!tabId) {
            console.error('[Background] 无法获取tab ID，导航失败');
            sendResponse({ 
                success: false, 
                error: '无法获取标签页ID',
                messageId: message.messageId 
            });
            return;
        }

        const url = message.command?.params?.url;
        if (!url) {
            console.error('[Background] 导航URL为空');
            sendResponse({ 
                success: false, 
                error: '导航URL为空',
                messageId: message.messageId 
            });
            return;
        }

        // 构建完整URL
        const targetUrl = url.startsWith('http') 
            ? url 
            : `https://www.zhipin.com${url}`;

        console.log(`[Background] 导航到: ${targetUrl}, tab ID: ${tabId}`);

        // 使用 chrome.tabs.update 进行导航
        chrome.tabs.update(tabId, { url: targetUrl }, (updatedTab) => {
            if (chrome.runtime.lastError) {
                console.error('[Background] chrome.tabs.update 失败:', chrome.runtime.lastError.message);
                sendResponse({ 
                    success: false, 
                    error: chrome.runtime.lastError.message || '导航失败',
                    messageId: message.messageId 
                });
                return;
            }

            console.log('[Background] chrome.tabs.update 成功，等待页面加载...');

            // 等待页面加载完成
            // 注意：在页面跳转过程中，content script会被重新加载
            // 但是background script的消息通道仍然保持开放，可以发送响应
            let responseSent = false;
            
            const listener = (changedTabId: number, changeInfo: chrome.tabs.TabChangeInfo, tab: chrome.tabs.Tab) => {
                if (changedTabId === tabId && changeInfo.status === 'complete') {
                    chrome.tabs.onUpdated.removeListener(listener);
                    console.log('[Background] 页面加载完成:', tab.url);
                    
                    // 发送成功响应（即使content script可能已经重新加载，仍然尝试发送）
                    if (!responseSent) {
                        try {
                            sendResponse({ 
                                success: true, 
                                data: { url: tab.url },
                                messageId: message.messageId 
                            });
                            responseSent = true;
                        } catch (error) {
                            // 如果发送失败（可能是因为content script已重新加载），记录日志但不抛出错误
                            console.warn('[Background] 发送导航响应失败（content script可能已重新加载）:', error);
                        }
                    }
                }
            };

            chrome.tabs.onUpdated.addListener(listener);

            // 超时处理（15秒）
            setTimeout(() => {
                chrome.tabs.onUpdated.removeListener(listener);
                console.log('[Background] 页面加载超时，但导航已启动');
                // 即使超时也认为导航已启动（因为chrome.tabs.update已经成功）
                if (!responseSent) {
                    try {
                        sendResponse({ 
                            success: true,
                            messageId: message.messageId 
                        });
                        responseSent = true;
                    } catch (error) {
                        console.warn('[Background] 发送导航超时响应失败:', error);
                    }
                }
            }, 15000);
        });
    }

    /**
     * 发送消息到BOSS页面
     */
    private sendToBossPage(command: BOSSCommand | undefined, tabId?: number): void {
        if (!command) return;

        if (tabId) {
            // 发送到指定标签页
            const message: PageMessage = {
                source: 'resume-mate-extension',
                command: command,
                timestamp: Date.now()
            };
            chrome.tabs.sendMessage(tabId, message).catch((error) => {
                console.error('发送消息到BOSS页面失败:', error);
            });
        } else {
            // 发送到所有BOSS页面
            chrome.tabs.query({ url: '*://*.zhipin.com/*' }, (tabs) => {
                tabs.forEach((tab) => {
                    if (tab.id) {
                        const message: PageMessage = {
                            source: 'resume-mate-extension',
                            command: command,
                            timestamp: Date.now()
                        };
                        chrome.tabs.sendMessage(tab.id, message).catch((error) => {
                            console.error('发送消息到BOSS页面失败:', error);
                        });
                    }
                });
            });
        }
    }

    /**
     * 广播消息
     */
    private broadcastMessage(message: PageMessage): void {
        this.connections.forEach((port) => {
            try {
                port.postMessage(message);
            } catch (error) {
                console.error('广播消息失败:', error);
            }
        });
    }

    /**
     * 打开欢迎页面
     */
    private openWelcomePage(): void {
        chrome.tabs.create({
            url: chrome.runtime.getURL('welcome.html')
        });
    }
}

// 初始化后台服务
new BackgroundService();

