/**
 * BOSS插件API服务
 * 封装与BOSS插件的通信
 */

import { BOSSCommand, BOSSResponse, CandidateInfo, MessageInfo, ResumeDetail } from '../shared/types/boss';
import { generateMessageId } from '../shared/utils';

export class BOSSPluginAPI {
    private bossWindow: Window | null = null;
    private messageHandlers: Map<string, (response: BOSSResponse) => void> = new Map();
    private isConnected: boolean = false;

    constructor() {
        this.setupMessageListener();
    }

    /**
     * 设置消息监听器
     */
    private setupMessageListener(): void {
        window.addEventListener('message', (event: MessageEvent) => {
            // 验证消息来源
            if (event.data?.source === 'boss-plugin' || event.data?.source === 'resume-mate-extension') {
                // 处理响应消息
                if (event.data.response) {
                    this.handleMessage(event.data);
                } else if (event.data.notification) {
                    // 保留通知处理（虽然不再使用，但保留以防万一）
                    this.handleBOSSPageNotification(event);
                }
            }
        });
    }

    /**
     * 处理来自BOSS页面的消息
     */
    private handleMessage(message: any): void {
        // Content script发送的响应格式：{ source: 'boss-plugin', response: { ...response, messageId }, timestamp }
        // 需要从 response.messageId 中获取 messageId
        if (message.response) {
            const messageId = message.response.messageId || message.messageId;
            if (messageId) {
                const handler = this.messageHandlers.get(messageId);
                if (handler) {
                    handler(message.response);
                    this.messageHandlers.delete(messageId);
                } else {
                    console.warn('[BOSSPluginAPI] 未找到消息处理器，messageId:', messageId, '已注册的handlers:', Array.from(this.messageHandlers.keys()));
                }
            } else {
                console.warn('[BOSSPluginAPI] 响应消息中缺少messageId:', message);
            }
        }
    }

    /**
     * 处理BOSS页面通知
     * 当BOSS页面打开或关闭时，会收到通知
     */
    private handleBOSSPageNotification(event: MessageEvent): void {
        const notification = event.data.notification;
        
        if (!notification) {
            return;
        }

        // 验证来源是否为BOSS页面
        if (!event.origin.includes('zhipin.com')) {
            return;
        }

        if (notification.type === 'boss-page-ready') {
            this.handleBOSSPageReady(event);
        } else if (notification.type === 'boss-page-closed') {
            this.handleBOSSPageClosed();
        }
    }

    /**
     * 处理BOSS页面就绪通知
     * 记录BOSS页面的窗口引用，建立连接
     */
    private handleBOSSPageReady(event: MessageEvent): void {
        // 记录BOSS页面的窗口引用
        // 注意：event.source 可能是 Window 对象
        if (event.source && event.source !== window) {
            try {
                this.bossWindow = event.source as Window;
                this.isConnected = true;
            } catch (error) {
                console.error('[BOSSPluginAPI] 记录BOSS窗口引用失败:', error);
            }
        }
    }

    /**
     * 处理BOSS页面关闭通知
     * 清除连接状态
     */
    private handleBOSSPageClosed(): void {
        this.bossWindow = null;
        this.isConnected = false;
    }

    /**
     * 打开BOSS页面（在新标签页中打开）
     * 注意：插件弹窗不需要保持打开状态，content script会自动注入到BOSS页面
     */
    async openBOSSPage(): Promise<Window> {
        return new Promise(async (resolve, reject) => {
            // 使用 _blank 打开新标签页，不传入窗口特征参数以确保打开标签页而非新窗口
            this.bossWindow = window.open(
                'https://www.zhipin.com',
                '_blank'
            );

            if (!this.bossWindow) {
                reject(new Error('无法打开BOSS页面，请检查浏览器弹窗设置'));
                return;
            }

            // 等待页面加载完成
            const checkLoaded = setInterval(() => {
                try {
                    if (this.bossWindow && !this.bossWindow.closed) {
                        if (this.bossWindow.document.readyState === 'complete') {
                            clearInterval(checkLoaded);
                            // 页面加载完成后，等待content script初始化（通常需要1-2秒）
                            setTimeout(async () => {
                                try {
                                    // 发送ping命令验证连接
                                    const pingResponse = await Promise.race([
                                        this.executeCommand({ type: 'ping', params: {} }),
                                        new Promise<BOSSResponse>((resolve) => 
                                            setTimeout(() => resolve({ success: false, error: '超时' }), 3000)
                                        )
                                    ]);
                                    
                                    if (pingResponse.success) {
                                        this.isConnected = true;
                                        resolve(this.bossWindow!);
                                    } else {
                                        // 即使ping失败，也认为页面已打开，用户可以手动重试连接
                                        console.warn('BOSS页面已打开，但插件连接验证失败，请确保插件已安装并启用');
                                        this.isConnected = false;
                                        resolve(this.bossWindow!);
                                    }
                                } catch (error) {
                                    console.warn('验证BOSS插件连接时出错:', error);
                                    // 即使验证失败，也认为页面已打开
                                    this.isConnected = false;
                                    resolve(this.bossWindow!);
                                }
                            }, 2000); // 等待2秒让content script初始化
                        }
                    } else {
                        clearInterval(checkLoaded);
                        reject(new Error('BOSS页面已关闭'));
                    }
                } catch (error) {
                    // 跨域检查，等待页面加载
                }
            }, 100);

            // 超时处理
            setTimeout(() => {
                clearInterval(checkLoaded);
                if (this.bossWindow && !this.bossWindow.closed) {
                    // 超时后仍然尝试验证连接
                    this.executeCommand({ type: 'ping', params: {} })
                        .then((response) => {
                            this.isConnected = response.success;
                            resolve(this.bossWindow!);
                        })
                        .catch(() => {
                            this.isConnected = false;
                            resolve(this.bossWindow!);
                        });
                } else {
                    reject(new Error('打开BOSS页面超时'));
                }
            }, 15000); // 增加超时时间到15秒
        });
    }

    /**
     * 注入BOSS页面脚本
     */
    private injectBossScript(): void {
        if (!this.bossWindow) return;

        try {
            // 尝试注入脚本（如果页面已加载）
            // 注意：由于跨域限制，直接eval可能无法工作
            // 实际应该通过postMessage与插件通信
            const script = `
                if (!window.bossPluginController) {
                    window.bossPluginController = true;
                }
            `;
            // 使用类型断言，因为eval在跨域情况下本来就不会工作
            const win = this.bossWindow as any;
            if (win.eval && typeof win.eval === 'function') {
                win.eval(script);
            }
        } catch (error) {
            console.warn('无法注入脚本（可能由于跨域限制）:', error);
        }
    }

    /**
     * 执行BOSS命令
     */
    async executeCommand(command: BOSSCommand): Promise<BOSSResponse> {
        if (!this.bossWindow || this.bossWindow.closed) {
            return {
                success: false,
                error: 'BOSS页面未打开或已关闭'
            };
        }

        const messageId = generateMessageId();
        const commandWithId = { ...command, messageId };

        return new Promise((resolve) => {
            // 注册响应处理器
            this.messageHandlers.set(messageId, (response: BOSSResponse) => {
                resolve(response);
            });

            // 发送命令到BOSS页面
            try {
                if (!this.bossWindow) {
                    this.messageHandlers.delete(messageId);
                    resolve({
                        success: false,
                        error: 'BOSS页面未打开',
                        messageId: messageId
                    });
                    return;
                }
                
                if (this.bossWindow.closed) {
                    this.messageHandlers.delete(messageId);
                    resolve({
                        success: false,
                        error: 'BOSS页面已关闭',
                        messageId: messageId
                    });
                    return;
                }
                
                const message = {
                    source: 'resume-mate-system',
                    command: commandWithId,
                    messageId: messageId,
                    timestamp: Date.now()
                };
                
                this.bossWindow.postMessage(
                    message,
                    'https://www.zhipin.com'
                );

                // 超时处理
                setTimeout(() => {
                    if (this.messageHandlers.has(messageId)) {
                        this.messageHandlers.delete(messageId);
                        resolve({
                            success: false,
                            error: '命令执行超时',
                            messageId: messageId
                        });
                    }
                }, 30000);
            } catch (error: any) {
                this.messageHandlers.delete(messageId);
                resolve({
                    success: false,
                    error: error.message || '发送命令失败',
                    messageId: messageId
                });
            }
        });
    }

    /**
     * 搜索候选人
     */
    async searchCandidates(keywords: string, filters?: any, limit?: number): Promise<CandidateInfo[]> {
        const response = await this.executeCommand({
            type: 'search_candidates',
            params: { keywords, filters, limit }
        });

        if (response.success && response.data) {
            return response.data as CandidateInfo[];
        }

        throw new Error(response.error || '搜索失败');
    }

    /**
     * 获取简历详情
     */
    async getResumeDetail(resumeUrl: string): Promise<ResumeDetail> {
        const response = await this.executeCommand({
            type: 'get_resume_detail',
            params: { resumeUrl }
        });

        if (response.success && response.data) {
            return response.data as ResumeDetail;
        }

        throw new Error(response.error || '获取简历详情失败');
    }

    /**
     * 发送消息
     */
    async sendMessage(resumeId: string, message: string): Promise<boolean> {
        const response = await this.executeCommand({
            type: 'send_message',
            params: { resumeId, message }
        });

        return response.success;
    }

    /**
     * 回复消息
     */
    async replyMessage(resumeId: string, message: string): Promise<boolean> {
        const response = await this.executeCommand({
            type: 'reply_message',
            params: { resumeId, message }
        });

        return response.success;
    }

    /**
     * 获取未读消息
     */
    async getUnreadMessages(): Promise<MessageInfo[]> {
        const response = await this.executeCommand({
            type: 'get_unread_messages',
            params: {}
        });

        if (response.success && response.data) {
            return response.data as MessageInfo[];
        }

        return [];
    }

    /**
     * 检查连接状态
     * 检查是否通过window.open打开了BOSS页面，并验证窗口是否仍然打开
     */
    checkConnection(): boolean {
        // 检查连接标志和窗口状态
        if (this.isConnected && this.bossWindow !== null) {
            try {
                // 检查窗口是否仍然打开（可能因跨域失败，但不影响）
                if (!this.bossWindow.closed) {
                    return true;
                } else {
                    // 窗口已关闭，清除连接状态
                    this.isConnected = false;
                    this.bossWindow = null;
                    return false;
                }
            } catch (error) {
                // 跨域检查可能失败，但如果isConnected为true，认为已连接
                // 因为插件会主动通知，所以这个状态应该是准确的
                return this.isConnected;
            }
        }
        
        // 没有已记录的连接
        return false;
    }
    
    /**
     * 尝试连接到已打开的BOSS页面
     * 通过发送ping命令验证连接是否真正建立
     */
    async tryConnectToExistingBOSSPage(): Promise<boolean> {
        // 如果没有通过window.open打开的窗口，无法连接
        if (!this.bossWindow || this.bossWindow.closed) {
            return false;
        }
        
        try {
            // 发送ping命令验证连接
            const response = await Promise.race([
                this.executeCommand({ type: 'ping', params: {} }),
                new Promise<BOSSResponse>((resolve) => 
                    setTimeout(() => resolve({ success: false, error: '超时' }), 3000)
                )
            ]);
            
            if (response.success) {
                this.isConnected = true;
                return true;
            } else {
                this.isConnected = false;
                return false;
            }
        } catch (error) {
            console.error('[BOSSPluginAPI] ping验证异常:', error);
            this.isConnected = false;
            return false;
        }
    }

    /**
     * 关闭BOSS页面
     */
    closeBOSSPage(): void {
        if (this.bossWindow && !this.bossWindow.closed) {
            this.bossWindow.close();
        }
        this.bossWindow = null;
        this.isConnected = false;
    }
}

// 导出单例
export const bossPluginAPI = new BOSSPluginAPI();

