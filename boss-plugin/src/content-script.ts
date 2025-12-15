/**
 * BOSS插件内容脚本
 * 在BOSS页面中注入并运行
 */

import { BOSSController } from './controllers/BOSSController';
import { BOSSCommand, BOSSResponse, PageMessage } from '@shared/types/boss';
import { generateMessageId } from '@shared/utils';

// 全局错误处理
window.addEventListener('error', (event) => {
    console.error('[BOSS Plugin] 全局错误:', {
        message: event.message,
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
        error: event.error,
        stack: event.error?.stack
    });
});

window.addEventListener('unhandledrejection', (event) => {
    console.error('[BOSS Plugin] 未处理的Promise拒绝:', {
        reason: event.reason,
        promise: event.promise
    });
});

class BOSSPlugin {
    private controller!: BOSSController;
    private isConnected: boolean = false;

    constructor() {
        try {
            this.controller = new BOSSController();
            this.setupMessageListener();
            // 检查是否有待执行的命令（页面跳转后恢复执行）
            this.checkPendingCommands();
            // 移除自动注入UI，改为可选（仅在调试模式下显示）
            // 用户可以通过点击插件图标查看状态，不需要在页面上显示UI面板
            // this.injectUI();
        } catch (error) {
            console.error('[BOSS Plugin] 初始化失败:', error);
            console.error('[BOSS Plugin] 错误堆栈:', error instanceof Error ? error.stack : '无堆栈信息');
            // 如果初始化失败，创建一个空的控制器作为后备
            // 注意：这可能会导致后续操作失败，但至少不会崩溃
            this.controller = {} as BOSSController;
            console.warn('[BOSS Plugin] 使用空控制器作为后备，后续操作可能失败');
        }
    }

    /**
     * 检查是否有待执行的命令（页面跳转后恢复执行）
     */
    private async checkPendingCommands(): Promise<void> {
        try {
            chrome.storage.local.get(['pendingCommand'], (result) => {
                if (result.pendingCommand) {
                    const pendingCommand = result.pendingCommand as {
                        command: BOSSCommand;
                        messageId: string;
                        timestamp: number;
                    };
                    
                    // 检查命令是否过期（超过30秒）
                    const now = Date.now();
                    if (now - pendingCommand.timestamp > 30000) {
                        console.log('[BOSS Plugin] 待执行的命令已过期，清除');
                        chrome.storage.local.remove(['pendingCommand']);
                        return;
                    }
                    
                    console.log('[BOSS Plugin] 发现待执行的命令，继续执行:', pendingCommand.command.type);
                    
                    // 清除待执行的命令（避免重复执行）
                    chrome.storage.local.remove(['pendingCommand']);
                    
                    // 等待页面加载完成后再执行
                    const waitForPageLoad = () => {
                        if (document.readyState === 'complete' || document.readyState === 'interactive') {
                            // 页面已加载，再等待一小段时间确保DOM完全渲染
                            setTimeout(async () => {
                                try {
                                    const response = await this.handleMessage({
                                        source: 'resume-mate-extension',
                                        command: pendingCommand.command,
                                        messageId: pendingCommand.messageId,
                                        timestamp: pendingCommand.timestamp
                                    });
                                    
                                    // 发送响应回前端（通过window.postMessage）
                                    this.sendResponse(response, pendingCommand.messageId);
                                } catch (error: any) {
                                    console.error('[BOSS Plugin] 执行待执行的命令失败:', error);
                                    const errorResponse: BOSSResponse = {
                                        success: false,
                                        error: error.message || '执行待执行的命令失败',
                                        messageId: pendingCommand.messageId
                                    };
                                    this.sendResponse(errorResponse, pendingCommand.messageId);
                                }
                            }, 1500); // 等待1.5秒确保DOM完全渲染
                        } else {
                            // 页面未加载完成，继续等待
                            setTimeout(waitForPageLoad, 500);
                        }
                    };
                    
                    // 开始等待页面加载
                    waitForPageLoad();
                }
            });
        } catch (error) {
            console.error('[BOSS Plugin] 检查待执行的命令失败:', error);
        }
    }

    /**
     * 设置消息监听器
     */
    private setupMessageListener(): void {
        window.addEventListener('message', async (event: MessageEvent<PageMessage>) => {
            // 验证消息来源
            if (event.data?.source === 'resume-mate-system') {
                try {
                    // handleMessage内部会调用sendResponse发送响应
                    await this.handleMessage(event.data);
                } catch (error: any) {
                    console.error('[BOSS Plugin] 处理消息时出错:', error);
                    // 发送错误响应
                    const errorResponse: BOSSResponse = {
                        success: false,
                        error: error.message || '未知错误',
                        messageId: event.data.messageId || event.data.command?.messageId
                    };
                    this.sendResponse(errorResponse, errorResponse.messageId);
                }
            }
        });

        // 监听来自扩展的消息
        chrome.runtime?.onMessage?.addListener((message, sender, sendResponse) => {
            if (message.source === 'resume-mate-extension') {
                // 检查命令是否需要导航（可能导致content script重新加载）
                const needsNavigation = message.command?.type === 'search_candidates' || 
                                       message.command?.type === 'get_unread_messages';
                
                // 如果需要导航，立即发送响应并返回false（不保持消息通道开放）
                // 这样可以避免页面跳转导致的消息通道关闭问题
                if (needsNavigation) {
                    console.log('[BOSS Plugin] 检测到需要导航的命令，立即发送响应避免消息通道关闭');
                    try {
                        // 立即发送响应，告诉前端命令已接收，正在处理
                        sendResponse({
                            success: true,
                            data: { 
                                navigating: true, 
                                message: '正在导航到目标页面，请稍候...',
                                commandType: message.command.type
                            },
                            messageId: message.messageId
                        });
                    } catch (err) {
                        console.error('[BOSS Plugin] 发送导航前响应失败:', err);
                    }
                    
                    // 保存命令到chrome.storage，以便页面跳转后恢复执行
                    chrome.storage.local.set({
                        pendingCommand: {
                            command: message.command,
                            messageId: message.messageId || generateMessageId(),
                            timestamp: Date.now()
                        }
                    });
                    
                    // 异步执行命令（会触发导航）
                    this.handleMessage(message).catch((error: any) => {
                        console.error('[BOSS Plugin] 处理需要导航的命令时发生错误:', error);
                    });
                    
                    // 返回false，不保持消息通道开放（因为已经发送了响应）
                    return false;
                }
                
                // 对于不需要导航的命令，正常处理
                // 使用 Promise 处理异步响应，确保 sendResponse 被调用
                const handleAsync = async () => {
                    try {
                        const response = await this.handleMessage(message);
                        return response;
                    } catch (error: any) {
                        console.error('[BOSS Plugin] 消息处理失败:', error);
                        return {
                            success: false,
                            error: error.message || '未知错误',
                            messageId: message.messageId
                        } as BOSSResponse;
                    }
                };
                
                // 立即调用并处理响应
                handleAsync()
                    .then((response) => {
                        try {
                            sendResponse(response);
                        } catch (err) {
                            console.error('[BOSS Plugin] 发送响应失败:', err);
                        }
                    })
                    .catch((error) => {
                        console.error('[BOSS Plugin] 处理消息时发生未捕获的错误:', error);
                        try {
                            sendResponse({
                                success: false,
                                error: error.message || '未知错误',
                                messageId: message.messageId
                            });
                        } catch (err) {
                            console.error('[BOSS Plugin] 发送错误响应失败:', err);
                        }
                    });
                
                return true; // 保持消息通道开放，等待异步响应
            }
            
            // 如果消息来源不匹配，也需要调用 sendResponse
            return false;
        });
    }

    /**
     * 处理来自主系统的消息
     */
    private async handleMessage(message: PageMessage): Promise<BOSSResponse> {
        // 处理ping命令（用于检查连接）
        if (message.command?.type === 'ping') {
            const pingResponse: BOSSResponse = {
                success: true,
                data: { pong: true },
                messageId: message.command?.messageId || message.messageId
            };
            // 发送ping响应
            this.sendResponse(pingResponse, pingResponse.messageId);
            return pingResponse;
        }
        try {
            if (message.command) {
                this.isConnected = true;
                
                // 检查 controller 是否有效
                if (!this.controller || typeof this.controller.executeCommand !== 'function') {
                    const error = 'Controller 未正确初始化，无法执行命令';
                    console.error('[BOSS Plugin]', error);
                    return {
                        success: false,
                        error: error,
                        messageId: message.messageId
                    };
                }
                
                const response = await this.controller.executeCommand(message.command);
                
                // 发送响应回主系统（通过window.postMessage，因为可能已经跳转到新页面）
                this.sendResponse(response, message.messageId);
                
                return response;
            } else {
                console.warn('[BOSS Plugin] 消息中没有命令');
            }
        } catch (error: any) {
            console.error('[BOSS Plugin] handleMessage 异常:', error);
            const errorResponse: BOSSResponse = {
                success: false,
                error: error.message || '未知错误',
                messageId: message.messageId
            };
            this.sendResponse(errorResponse, message.messageId);
            return errorResponse;
        }

        return { success: false, error: '无效的命令' };
    }

    /**
     * 发送响应回主系统
     */
    private sendResponse(response: BOSSResponse, messageId?: string): void {
        const responseMessage: PageMessage = {
            source: 'boss-plugin',
            response: {
                ...response,
                messageId: messageId || generateMessageId()
            },
            timestamp: Date.now()
        };

        // 优先通过 window.opener 发送（如果是通过 window.open 打开的）
        if (window.opener && !window.opener.closed) {
            try {
                window.opener.postMessage(responseMessage, '*');
                return; // 成功发送后返回，不再使用其他方式
            } catch (error) {
                console.error('[BOSS Plugin] 通过window.opener发送响应失败:', error);
            }
        }

        // 备用：发送到父窗口（如果是从iframe打开的）
        if (window.parent !== window) {
            try {
                window.parent.postMessage(responseMessage, '*');
            } catch (error) {
                console.error('[BOSS Plugin] 通过window.parent发送响应失败:', error);
            }
        }

        // 发送到扩展（用于popup等场景）
        if (chrome.runtime?.id) {
            chrome.runtime.sendMessage(responseMessage);
        }
    }

    /**
     * 注入UI控制面板（可选，仅在调试模式下使用）
     * 注意：此UI面板已默认禁用，因为：
     * 1. 用户可以通过点击插件图标查看状态（popup）
     * 2. 用户在前端系统中操作，不需要在BOSS页面上看到状态
     * 3. 自动弹出的UI可能干扰用户正常使用BOSS网站
     * 
     * 如需启用，可以：
     * 1. 在构造函数中调用 this.injectUI()
     * 2. 或通过 window.bossPlugin.showUI() 手动显示
     */
    private injectUI(): void {
        // 检查是否已经注入
        if (document.getElementById('resume-mate-control-panel')) {
            return;
        }

        const controlPanel = document.createElement('div');
        controlPanel.id = 'resume-mate-control-panel';
        controlPanel.innerHTML = `
            <div style="
                position: fixed;
                top: 10px;
                right: 10px;
                z-index: 999999;
                background: white;
                border: 2px solid #1890ff;
                border-radius: 8px;
                padding: 12px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                min-width: 200px;
            ">
                <div style="
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    margin-bottom: 8px;
                ">
                    <h4 style="margin: 0; font-size: 14px; color: #1890ff;">
                        🚀 智能招聘助手
                    </h4>
                    <button id="rm-close-btn" style="
                        background: none;
                        border: none;
                        font-size: 18px;
                        cursor: pointer;
                        color: #999;
                    ">×</button>
                </div>
                <div id="rm-connection-status" style="
                    padding: 8px;
                    background: #f5f5f5;
                    border-radius: 4px;
                    font-size: 12px;
                    margin-bottom: 8px;
                ">
                    <span id="rm-status-text">未连接</span>
                </div>
                <div style="font-size: 11px; color: #666; margin-top: 8px;">
                    请在我们的系统中打开BOSS页面
                </div>
            </div>
        `;

        document.body.appendChild(controlPanel);

        // 绑定关闭按钮
        const closeBtn = controlPanel.querySelector('#rm-close-btn');
        closeBtn?.addEventListener('click', () => {
            controlPanel.style.display = 'none';
        });

        // 更新连接状态
        this.updateConnectionStatus();
    }

    /**
     * 显示UI面板（供调试使用）
     */
    public showUI(): void {
        this.injectUI();
    }

    /**
     * 更新连接状态
     */
    private updateConnectionStatus(): void {
        const statusElement = document.getElementById('rm-status-text');
        if (statusElement) {
            if (this.isConnected) {
                statusElement.textContent = '✅ 已连接';
                statusElement.style.color = '#52c41a';
            } else {
                statusElement.textContent = '⏳ 未连接';
                statusElement.style.color = '#faad14';
            }
        }
    }

    /**
     * 检查连接状态
     */
    public checkConnection(): void {
        // 尝试发送ping消息
        const pingMessage: PageMessage = {
            source: 'boss-plugin',
            timestamp: Date.now()
        };

        window.postMessage(pingMessage, '*');
    }

    /**
     * 广播BOSS页面已准备好
     * 主动通知所有可能的ResumeMate页面，BOSS页面已打开并准备好接收命令
     */
    private broadcastBOSSPageReady(): void {
        const readyMessage: PageMessage = {
            source: 'boss-plugin',
            messageId: generateMessageId(),
            timestamp: Date.now(),
            notification: {
                type: 'boss-page-ready',
                url: window.location.href,
                ready: true
            }
        };

        // 向所有窗口广播（使用 '*' 作为targetOrigin）
        // 注意：这会在同源策略允许的范围内广播
        window.postMessage(readyMessage, '*');
        
        // 也向父窗口发送（如果是从iframe打开的）
        if (window.parent !== window) {
            window.parent.postMessage(readyMessage, '*');
        }
        
        // 定期重新广播，确保前端能收到（每3秒一次，最多广播10次）
        let broadcastCount = 0;
        const maxBroadcasts = 10;
        const broadcastInterval = setInterval(() => {
            if (broadcastCount >= maxBroadcasts) {
                clearInterval(broadcastInterval);
                return;
            }
            broadcastCount++;
            
            // 重新发送消息
            window.postMessage(readyMessage, '*');
            if (window.parent !== window) {
                window.parent.postMessage(readyMessage, '*');
            }
        }, 3000);
        
        // 将广播方法暴露到全局，方便调试
        (window as any).bossPluginBroadcast = () => {
            window.postMessage(readyMessage, '*');
            if (window.parent !== window) {
                window.parent.postMessage(readyMessage, '*');
            }
        };
    }

    /**
     * 设置页面关闭监听
     * 当页面关闭时，通知前端连接已断开
     */
    private setupPageCloseListener(): void {
        // 监听页面卸载事件
        window.addEventListener('beforeunload', () => {
            const closeMessage: PageMessage = {
                source: 'boss-plugin',
                messageId: generateMessageId(),
                timestamp: Date.now(),
                notification: {
                    type: 'boss-page-closed',
                    url: window.location.href,
                    ready: false
                }
            };

            // 尝试发送关闭通知（可能因为页面正在关闭而失败，但不影响）
            try {
                window.postMessage(closeMessage, '*');
                if (window.parent !== window) {
                    window.parent.postMessage(closeMessage, '*');
                }
            } catch (error) {
                // 忽略错误，因为页面可能正在关闭
            }
        });

        // 监听页面可见性变化（当标签页被切换时）
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                // 页面隐藏时，可以发送一个通知（可选）
                // 这里不发送，因为只是切换标签页，不是关闭页面
            } else {
                // 页面重新可见时，重新广播就绪消息
                this.broadcastBOSSPageReady();
            }
        });
    }
}

// 初始化插件
try {
    let pluginInstance: BOSSPlugin;
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            try {
                pluginInstance = new BOSSPlugin();
                // 导出给调试使用
                (window as any).bossPlugin = {
                    showUI: () => pluginInstance.showUI(),
                    checkConnection: () => pluginInstance.checkConnection()
                };
            } catch (error) {
                console.error('DOMContentLoaded 时初始化插件失败:', error);
            }
        });
    } else {
        try {
            pluginInstance = new BOSSPlugin();
            // 导出给调试使用
            (window as any).bossPlugin = {
                showUI: () => pluginInstance.showUI(),
                checkConnection: () => pluginInstance.checkConnection()
            };
        } catch (error) {
            console.error('初始化插件失败:', error);
        }
    }
} catch (error) {
    console.error('插件加载失败:', error);
}

