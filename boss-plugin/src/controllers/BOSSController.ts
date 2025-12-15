/**
 * BOSS页面控制器
 * 负责在BOSS页面执行各种操作
 */

import { BOSSCommand, BOSSResponse, CandidateInfo, MessageInfo, ResumeDetail, PageMessage } from '@shared/types/boss';
import { waitForElement, waitForPageLoad, delay, generateMessageId } from '@shared/utils';

export class BOSSController {
    private isInitialized: boolean = false;
    private currentPage: string = '';
    private isLoggedIn: boolean = false;

    constructor() {
        try {
            this.initialize();
        } catch (error) {
            console.error('BOSS控制器初始化失败:', error);
            // 即使初始化失败，也标记为已初始化，避免重复初始化
            this.isInitialized = true;
        }
    }

    /**
     * 初始化控制器
     */
    private async initialize() {
        try {
            this.currentPage = window.location.pathname;
            
            // 确保DOM已加载后再检查登录状态
            if (document.body) {
                this.checkLoginStatus();
                this.setupLoginStatusObserver();
            } else {
                // 如果DOM未加载，等待加载完成
                if (document.readyState === 'loading') {
                    document.addEventListener('DOMContentLoaded', () => {
                        try {
                            this.checkLoginStatus();
                            this.setupLoginStatusObserver();
                        } catch (error) {
                            console.error('DOMContentLoaded 回调执行失败:', error);
                        }
                    });
                } else {
                    // 如果DOM已加载但body还不存在，等待一下
                    window.setTimeout(() => {
                        try {
                            this.checkLoginStatus();
                            this.setupLoginStatusObserver();
                        } catch (error) {
                            console.error('延迟初始化失败:', error);
                        }
                    }, 100);
                }
            }
            
            this.isInitialized = true;
            console.log('BOSS控制器初始化完成');
        } catch (error) {
            console.error('BOSS控制器初始化过程出错:', error);
            throw error;
        }
    }

    /**
     * 设置登录状态观察器
     */
    private setupLoginStatusObserver(): void {
        if (!document.body) {
            return;
        }
        
        try {
            // 防抖：避免频繁检查登录状态
            let checkTimeout: ReturnType<typeof setTimeout> | null = null;
            const debouncedCheckLoginStatus = () => {
                if (checkTimeout) {
                    clearTimeout(checkTimeout);
                }
                checkTimeout = setTimeout(() => {
                    this.checkLoginStatus();
                }, 500); // 500ms 防抖
            };
            
            // 监听DOM变化，自动更新登录状态
            const observer = new MutationObserver(() => {
                debouncedCheckLoginStatus();
            });
            observer.observe(document.body, {
                childList: true,
                subtree: true,
                attributes: true,
                attributeFilter: ['class', 'id']
            });
        } catch (error) {
            console.warn('设置登录状态观察器失败:', error);
        }
    }

    /**
     * 检查登录状态
     */
    private checkLoginStatus(): void {
        try {
            // 更准确的登录状态检测
            // 1. 检查是否有用户相关元素（头像、用户菜单等）
            const hasUserElements = !!(
                document.querySelector('[class*="user"]') ||
                document.querySelector('[class*="avatar"]') ||
                document.querySelector('[class*="profile"]') ||
                document.querySelector('[id*="user"]') ||
                document.querySelector('[id*="avatar"]')
            );
            
            // 2. 检查是否有登录按钮（如果存在说明未登录）
            const hasLoginButton = !!(
                document.querySelector('.login-btn') ||
                document.querySelector('[class*="login-btn"]') ||
                document.querySelector('[class*="loginButton"]')
            );
            
            // 3. 检查URL - 如果在聊天页面或消息页面，说明已经登录
            const isChatPage = window.location.href.includes('/chat') || 
                              window.location.href.includes('/message') ||
                              window.location.href.includes('/web/chat') ||
                              window.location.href.includes('/web/geek');
            
            // 4. 检查是否有会话相关的存储
            let hasSession = false;
            try {
                hasSession = document.cookie.includes('session') || 
                            document.cookie.includes('token') ||
                            localStorage.length > 0 ||
                            sessionStorage.length > 0;
            } catch (cookieError) {
                // 如果无法访问cookie或storage（可能是跨域问题），忽略
                console.warn('无法访问cookie或storage:', cookieError);
            }
            
            // 综合判断：有用户元素且没有登录按钮，或者是在聊天/消息页面，或者有会话
            const wasLoggedIn = this.isLoggedIn;
            this.isLoggedIn = (hasUserElements && !hasLoginButton) || isChatPage || hasSession;
            
            // 只在状态变化时打印日志，避免频繁输出
            if (wasLoggedIn !== this.isLoggedIn) {
                console.log('登录状态变化:', {
                    wasLoggedIn,
                    isLoggedIn: this.isLoggedIn,
                    hasUserElements,
                    hasLoginButton,
                    isChatPage,
                    hasSession,
                    url: window.location.href
                });
            }
        } catch (error) {
            console.error('检查登录状态失败:', error);
            // 如果检查失败，保持当前状态不变
        }
    }

    /**
     * 执行BOSS命令
     */
    async executeCommand(command: BOSSCommand): Promise<BOSSResponse> {
        try {
            console.log('[BOSSController] 执行命令:', {
                type: command.type,
                messageId: command.messageId,
                hasParams: !!command.params
            });
            const messageId = command.messageId;

            switch (command.type) {
                case 'search_candidates':
                    return await this.searchCandidates(command.params as { keywords: string; filters?: any; limit?: number }, messageId);
                case 'get_resume_detail':
                    return await this.getResumeDetail(command.params as { resumeUrl: string }, messageId);
                case 'send_message':
                    return await this.sendMessage(command.params as { resumeId: string; message: string }, messageId);
                case 'reply_message':
                    return await this.replyMessage(command.params as { resumeId: string; message: string }, messageId);
                case 'get_unread_messages':
                    return await this.getUnreadMessages(messageId);
                case 'check_login_status':
                    // 重新检查登录状态
                    console.log('[BOSSController] 检查登录状态...');
                    this.checkLoginStatus();
                    console.log('[BOSSController] 登录状态检查结果:', this.isLoggedIn);
                    return {
                        success: true,
                        data: this.isLoggedIn,
                        messageId: messageId
                    };
                case 'navigate':
                    return await this.navigate(command.params as { url: string });
                case 'click':
                    return await this.clickElement(command.params as { selector: string });
                case 'input':
                    return await this.inputText(command.params as { selector: string; text: string });
                case 'screenshot':
                    return await this.takeScreenshot();
                case 'evaluate':
                    return await this.evaluateScript(command.params as { script: string });
                case 'wait':
                    return await this.wait(command.params as { timeout: number; selector?: string });
                case 'get_text':
                    return await this.getText(command.params as { selector: string });
                case 'get_html':
                    return await this.getHTML(command.params as { selector?: string });
                default:
                    return {
                        success: false,
                        error: `不支持的命令类型: ${command.type}`,
                        messageId: messageId
                    };
            }
        } catch (error: any) {
            console.error('[BOSSController] 执行命令失败:', error);
            console.error('[BOSSController] 错误详情:', {
                message: error.message,
                stack: error.stack,
                name: error.name,
                commandType: command.type
            });
            return {
                success: false,
                error: error.message || '未知错误',
                messageId: command.messageId
            };
        }
    }

    /**
     * 搜索候选人
     */
    private async searchCandidates(params: { keywords: string; filters?: any; limit?: number }, messageId?: string): Promise<BOSSResponse> {
        try {
            // 1. 检查并导航到搜索页面
            // 修复：招聘者使用 /web/chat/search，不是求职者的 /web/geek/jobs
            if (!this.isOnSearchPage()) {
                console.log('[BOSSController] 不在搜索页面，导航到 /web/chat/search');
                
                // 导航到搜索页面
                const navigateResult = await this.navigate({ url: '/web/chat/search' });
                if (!navigateResult.success) {
                    return {
                        success: false,
                        error: '导航失败: ' + navigateResult.error,
                        messageId: messageId
                    };
                }
                
                // 由于页面跳转，content script 会被重新加载
                // 我们需要等待页面加载完成，然后检查是否在正确的页面
                // 注意：在页面跳转后，当前执行上下文可能会丢失
                // 所以我们需要使用轮询来检查页面状态
                console.log('[BOSSController] 等待页面跳转完成...');
                await delay(2000); // 等待页面开始加载
                
                // 轮询检查页面是否已加载并到达目标页面
                let retryCount = 0;
                const maxRetries = 10; // 增加重试次数
                while (retryCount < maxRetries) {
                    // 检查页面是否已加载
                    if (document.readyState === 'complete' || document.readyState === 'interactive') {
                        // 检查是否在搜索页面
                        if (this.isOnSearchPage()) {
                            console.log('[BOSSController] 成功到达搜索页面');
                            break;
                        }
                    }
                    
                    console.log(`[BOSSController] 等待页面加载... (${retryCount + 1}/${maxRetries}), readyState: ${document.readyState}`);
                    await delay(1000);
                    retryCount++;
                }
                
                // 最终检查
                if (!this.isOnSearchPage()) {
                    console.error('[BOSSController] 导航后未到达搜索页面，当前路径:', window.location.pathname);
                    return { 
                        success: false, 
                        error: '导航到搜索页面失败，当前页面: ' + window.location.pathname + '，请手动刷新页面后重试',
                        messageId: messageId
                    };
                }
                
                // 额外等待，确保页面元素已渲染
                await delay(1500);
            } else {
                // 已在搜索页面，但可能是页面跳转后恢复执行，需要等待搜索输入框渲染
                console.log('[BOSSController] 已在搜索页面，等待搜索输入框渲染...');
                await delay(2000); // 等待渲染
            }

            // 2. 等待搜索输入框出现（使用多个可能的选择器）
            console.log('[BOSSController] 等待搜索输入框...');
            const searchInputSelectors = [
                'input[name="query"]',
                'input[placeholder*="搜索"]',
                'input[type="text"][class*="search"]',
                'input[class*="query"]',
                '.search-input input',
                'input.search-input'
            ];
            
            let searchInput: HTMLElement | null = null;
            for (const selector of searchInputSelectors) {
                const element = await waitForElement(selector, 3000);
                if (element && element instanceof HTMLElement) {
                    searchInput = element;
                    console.log(`[BOSSController] 找到搜索输入框: ${selector}`);
                    break;
                }
            }
            
            if (!searchInput) {
                // 尝试更通用的方法：查找所有input元素
                console.log('[BOSSController] 尝试查找所有input元素...');
                await delay(1000);
                const allInputs = document.querySelectorAll('input[type="text"]');
                console.log(`[BOSSController] 找到 ${allInputs.length} 个文本输入框`);
                
                // 查找最可能的搜索框（通常在页面顶部）
                for (let i = 0; i < allInputs.length; i++) {
                    const input = allInputs[i] as HTMLInputElement;
                    const placeholder = input.placeholder || '';
                    const className = input.className || '';
                    if (placeholder.includes('搜索') || 
                        placeholder.includes('关键词') ||
                        className.includes('search') ||
                        className.includes('query')) {
                        searchInput = input;
                        console.log(`[BOSSController] 找到可能的搜索框: ${placeholder || className}`);
                        break;
                    }
                }
            }
            
            if (!searchInput) {
                return { 
                    success: false, 
                    error: '搜索输入框未找到，请确认页面已完全加载',
                    messageId: messageId
                };
            }

            // 3. 输入搜索关键词
            console.log(`[BOSSController] 输入搜索关键词: ${params.keywords}`);
            (searchInput as HTMLInputElement).value = params.keywords;
            searchInput.dispatchEvent(new Event('input', { bubbles: true }));
            searchInput.dispatchEvent(new Event('change', { bubbles: true }));
            await delay(300);

            // 4. 查找并点击搜索按钮
            const searchButtonSelectors = [
                'button[type="submit"]',
                'button.search-btn',
                'button[class*="search"]',
                '.search-button',
                'button:contains("搜索")'
            ];
            
            let searchButton: HTMLElement | null = null;
            for (const selector of searchButtonSelectors) {
                const element = await waitForElement(selector, 2000);
                if (element && element instanceof HTMLElement) {
                    searchButton = element;
                    console.log(`[BOSSController] 找到搜索按钮: ${selector}`);
                    break;
                }
            }
            
            // 如果找不到按钮，尝试按回车键
            if (!searchButton) {
                console.log('[BOSSController] 未找到搜索按钮，尝试按回车键');
                const enterEvent = new KeyboardEvent('keydown', {
                    key: 'Enter',
                    code: 'Enter',
                    keyCode: 13,
                    bubbles: true
                });
                searchInput.dispatchEvent(enterEvent);
            } else {
                (searchButton as HTMLElement).click();
            }
            
            await delay(2000);

            // 5. 等待搜索结果加载（使用多个可能的选择器）
            console.log('[BOSSController] 等待搜索结果加载...');
            const resultSelectors = [
                '.job-list',
                '.candidate-list',
                '.search-result',
                '[class*="result"]',
                '[class*="list"]'
            ];
            
            let hasResults = false;
            for (const selector of resultSelectors) {
                const result = await waitForElement(selector, 3000);
                if (result) {
                    console.log(`[BOSSController] 找到搜索结果容器: ${selector}`);
                    hasResults = true;
                    break;
                }
            }
            
            if (!hasResults) {
                console.warn('[BOSSController] 未找到搜索结果容器，继续提取...');
            }

            // 6. 提取搜索结果
            const candidates = this.extractSearchResults(params.limit || 20);
            console.log(`[BOSSController] 提取到 ${candidates.length} 个候选人`);

            return {
                success: true,
                data: candidates,
                messageId: messageId
            };
        } catch (error: any) {
            console.error('[BOSSController] 搜索候选人失败:', error);
            return {
                success: false,
                error: error.message || '搜索失败',
                messageId: messageId
            };
        }
    }

    /**
     * 提取搜索结果
     */
    private extractSearchResults(limit: number): CandidateInfo[] {
        const candidates: CandidateInfo[] = [];
        const jobCards = document.querySelectorAll('.job-card-wrapper');

        for (let i = 0; i < Math.min(jobCards.length, limit); i++) {
            const card = jobCards[i];
            const title = card.querySelector('.job-title')?.textContent?.trim() || '';
            const company = card.querySelector('.company-name')?.textContent?.trim() || '';
            const salary = card.querySelector('.salary')?.textContent?.trim() || '';
            const location = card.querySelector('.job-area')?.textContent?.trim() || '';
            const link = card.querySelector('a')?.getAttribute('href') || '';
            const resumeId = link.split('/').pop() || '';

            if (title && company) {
                candidates.push({
                    name: title,
                    position: title,
                    company: company,
                    salary: salary,
                    location: location,
                    resumeId: resumeId,
                    resumeUrl: link
                });
            }
        }

        return candidates;
    }

    /**
     * 获取简历详情
     */
    private async getResumeDetail(params: { resumeUrl: string }, messageId?: string): Promise<BOSSResponse> {
        try {
            // 导航到简历页面
            if (window.location.href !== params.resumeUrl) {
                window.location.href = params.resumeUrl;
                await waitForPageLoad();
                await delay(2000);
            }

            // 提取简历信息
            const resumeDetail = this.extractResumeDetail();

            return {
                success: true,
                data: resumeDetail,
                messageId: messageId
            };
        } catch (error: any) {
            return {
                success: false,
                error: error.message,
                messageId: messageId
            };
        }
    }

    /**
     * 提取简历详情
     */
    private extractResumeDetail(): ResumeDetail {
        const name = document.querySelector('.name')?.textContent?.trim() || '';
        const position = document.querySelector('.position')?.textContent?.trim() || '';
        const experience = document.querySelector('.experience')?.textContent?.trim() || '';
        const education = document.querySelector('.education')?.textContent?.trim() || '';
        const skills = Array.from(document.querySelectorAll('.skill-tag'))
            .map(tag => tag.textContent?.trim() || '')
            .filter(Boolean);

        const workExperience = Array.from(document.querySelectorAll('.work-experience')).map(exp => ({
            company: exp.querySelector('.company')?.textContent?.trim() || '',
            position: exp.querySelector('.position')?.textContent?.trim() || '',
            duration: exp.querySelector('.duration')?.textContent?.trim() || '',
            description: exp.querySelector('.description')?.textContent?.trim() || ''
        }));

        const projects = Array.from(document.querySelectorAll('.project')).map(proj => ({
            name: proj.querySelector('.project-name')?.textContent?.trim() || '',
            description: proj.querySelector('.project-desc')?.textContent?.trim() || '',
            duration: proj.querySelector('.project-duration')?.textContent?.trim() || ''
        }));

        return {
            name,
            position,
            experience,
            education,
            skills,
            workExperience,
            projects,
            bossResumeId: window.location.pathname.split('/').pop() || '',
            bossUrl: window.location.href
        };
    }

    /**
     * 发送消息
     */
    private async sendMessage(params: { resumeId: string; message: string }, messageId?: string): Promise<BOSSResponse> {
        try {
            // 导航到简历页面
            // 修复：BOSS的简历详情页路径是 /job_detail/{resumeId}.html
            // 如果resumeId已经包含.html，直接使用；否则添加.html
            const resumeId = params.resumeId.endsWith('.html') ? params.resumeId : `${params.resumeId}.html`;
            const resumeUrl = `/job_detail/${resumeId}`;
            await this.navigate({ url: resumeUrl });
            await delay(2000);

            // 点击"立即沟通"按钮
            const chatButton = await waitForElement('.btn-startchat');
            if (chatButton) {
                (chatButton as HTMLElement).click();
                await delay(1000);
            }

            // 等待聊天窗口打开
            const chatInput = await waitForElement('.chat-input textarea');
            if (!chatInput) {
                return { success: false, error: '聊天输入框未找到' };
            }

            // 输入消息
            (chatInput as HTMLTextAreaElement).value = params.message;
            chatInput.dispatchEvent(new Event('input', { bubbles: true }));

            // 发送消息
            const sendButton = await waitForElement('.btn-send');
            if (sendButton) {
                (sendButton as HTMLElement).click();
                await delay(1000);
            }

            return {
                success: true,
                data: { message: '消息发送成功' },
                messageId: messageId
            };
        } catch (error: any) {
            return {
                success: false,
                error: error.message,
                messageId: messageId
            };
        }
    }

    /**
     * 回复消息
     */
    private async replyMessage(params: { resumeId: string; message: string }, messageId?: string): Promise<BOSSResponse> {
        try {
            // 导航到聊天页面
            // 修复：BOSS的聊天页面路径是 /web/chat/index
            if (!this.isOnMessagesPage()) {
                await this.navigate({ url: '/web/chat/index' });
                await delay(2000);
            }

            // 等待消息列表加载
            await waitForElement('.chat-list, .message-list', 5000);
            
            // 尝试找到对应的聊天（通过resumeId）
            // 注意：resumeId可能是职位ID，需要在消息列表中查找对应的聊天
            // 这里先尝试直接查找聊天输入框，如果找不到，可能需要点击对应的聊天项
            const chatInput = await waitForElement('.chat-input textarea, .message-input textarea', 3000);
            if (!chatInput) {
                // 如果找不到输入框，可能需要先点击对应的聊天项
                // 这里暂时返回错误，后续可以改进为自动查找并点击对应的聊天
                return { success: false, error: '聊天输入框未找到，请确保已打开对应的聊天窗口' };
            }

            // 输入回复内容
            (chatInput as HTMLTextAreaElement).value = params.message;
            chatInput.dispatchEvent(new Event('input', { bubbles: true }));

            // 发送回复
            const sendButton = await waitForElement('.btn-send');
            if (sendButton) {
                (sendButton as HTMLElement).click();
                await delay(1000);
            }

            return {
                success: true,
                data: { message: '回复发送成功' },
                messageId: messageId
            };
        } catch (error: any) {
            return {
                success: false,
                error: error.message,
                messageId: messageId
            };
        }
    }

    /**
     * 获取未读消息
     */
    private async getUnreadMessages(messageId?: string): Promise<BOSSResponse> {
        try {
            // 1. 检查并导航到消息页面
            if (!this.isOnMessagesPage()) {
                console.log('[BOSSController] 不在消息页面，导航到 /web/chat/index');
                
                // 导航到消息页面
                const navigateResult = await this.navigate({ url: '/web/chat/index' });
                if (!navigateResult.success) {
                    return {
                        success: false,
                        error: '导航失败: ' + navigateResult.error,
                        messageId: messageId
                    };
                }
                
                // 由于页面跳转，content script 会被重新加载
                // 我们需要等待页面加载完成，然后检查是否在正确的页面
                console.log('[BOSSController] 等待页面跳转完成...');
                await delay(2000); // 等待页面开始加载
                
                // 轮询检查页面是否已加载并到达目标页面
                let retryCount = 0;
                const maxRetries = 10; // 增加重试次数
                while (retryCount < maxRetries) {
                    // 检查页面是否已加载
                    if (document.readyState === 'complete' || document.readyState === 'interactive') {
                        // 检查是否在消息页面
                        if (this.isOnMessagesPage()) {
                            console.log('[BOSSController] 成功到达消息页面');
                            break;
                        }
                    }
                    
                    console.log(`[BOSSController] 等待消息页面加载... (${retryCount + 1}/${maxRetries}), readyState: ${document.readyState}`);
                    await delay(1000);
                    retryCount++;
                }
                
                // 最终检查
                if (!this.isOnMessagesPage()) {
                    console.error('[BOSSController] 导航后未到达消息页面，当前路径:', window.location.pathname);
                    return { 
                        success: false, 
                        error: '导航到消息页面失败，当前页面: ' + window.location.pathname + '，请手动刷新页面后重试',
                        messageId: messageId
                    };
                }
                
                // 额外等待，确保页面元素已渲染
                await delay(1500);
            } else {
                // 已在消息页面，但可能是页面跳转后恢复执行，需要等待消息列表渲染
                console.log('[BOSSController] 已在消息页面，等待消息列表渲染...');
                await delay(2000); // 等待消息列表渲染
            }

            // 2. 等待消息列表加载（使用多个可能的选择器）
            console.log('[BOSSController] 等待消息列表加载...');
            const messageListSelectors = [
                '.chat-list',
                '.message-list',
                '[class*="chat-list"]',
                '[class*="message-list"]',
                '.chat-item-list',
                '.message-item-list'
            ];
            
            let messageList: Element | null = null;
            for (const selector of messageListSelectors) {
                messageList = await waitForElement(selector, 5000);
                if (messageList) {
                    console.log(`[BOSSController] 找到消息列表: ${selector}`);
                    break;
                }
            }
            
            if (!messageList) {
                // 如果找不到消息列表容器，尝试查找消息项
                console.log('[BOSSController] 未找到消息列表容器，尝试查找消息项...');
                await delay(1000);
                const messageItems = document.querySelectorAll('.chat-item, .message-item, [class*="chat-item"], [class*="message-item"]');
                if (messageItems.length === 0) {
                    return { 
                        success: false, 
                        error: '消息列表未找到，请确认页面已完全加载',
                        messageId: messageId
                    };
                }
                console.log(`[BOSSController] 找到 ${messageItems.length} 个消息项`);
            }

            // 3. 提取未读消息
            const messages = this.extractUnreadMessages();
            const messageCount = messages ? messages.length : 0;
            console.log(`[BOSSController] 提取到 ${messageCount} 条未读消息`);

            // 确保返回的数据格式正确（保持数组格式以兼容前端）
            return {
                success: true,
                data: messages || [], // 确保返回数组，不会是 undefined
                messageId: messageId
            };
        } catch (error: any) {
            console.error('[BOSSController] 获取未读消息失败:', error);
            return {
                success: false,
                error: error.message || '获取未读消息失败',
                messageId: messageId
            };
        }
    }

    /**
     * 提取未读消息
     */
    private extractUnreadMessages(): MessageInfo[] {
        const messages: MessageInfo[] = [];
        const messageItems = document.querySelectorAll('.chat-item');

        for (let item of messageItems) {
            const hasUnread = item.querySelector('.unread-badge');
            if (hasUnread) {
                const name = item.querySelector('.name')?.textContent?.trim() || '';
                const lastMessage = item.querySelector('.last-message')?.textContent?.trim() || '';
                const time = item.querySelector('.time')?.textContent?.trim() || '';
                const link = item.querySelector('a')?.getAttribute('href') || '';
                const resumeId = link.split('/').pop() || '';

                messages.push({
                    resumeId,
                    name,
                    lastMessage,
                    time,
                    link
                });
            }
        }

        return messages;
    }

    /**
     * 导航到指定URL
     * 方案1：通过Background Script处理导航，避免content script重新加载导致的消息通道关闭
     * 
     * 注意：导航会导致content script重新加载，因此：
     * 1. 立即发送导航请求到background script（不等待响应）
     * 2. 立即返回成功，告诉调用者导航已开始
     * 3. 调用者需要等待页面加载完成后再继续执行
     */
    private async navigate(params: { url: string }): Promise<BOSSResponse> {
        try {
            const targetUrl = params.url.startsWith('http') 
                ? params.url 
                : `${window.location.origin}${params.url}`;
            console.log(`[BOSSController] 请求导航到: ${targetUrl}`);
            
            // 通过background script处理导航
            // 注意：不等待响应，因为页面跳转会导致content script重新加载
            const navigateMessage: PageMessage = {
                source: 'boss-plugin',
                command: {
                    type: 'navigate',
                    params: { url: targetUrl },
                    messageId: generateMessageId()
                },
                messageId: generateMessageId(),
                timestamp: Date.now()
            };

            // 发送导航请求到background script（不等待响应）
            chrome.runtime.sendMessage(navigateMessage, () => {
                // 忽略响应，因为content script可能会在导航时重新加载
                if (chrome.runtime.lastError) {
                    console.warn('[BOSSController] 发送导航请求时出现错误（可能因为页面正在跳转）:', chrome.runtime.lastError.message);
                }
            });
            
            // 立即返回成功，告诉调用者导航已开始
            // 调用者需要等待页面加载完成后再继续执行
            return { success: true };
        } catch (error: any) {
            console.error('[BOSSController] 导航失败:', error);
            return { success: false, error: error.message };
        }
    }

    /**
     * 点击元素
     */
    private async clickElement(params: { selector: string }): Promise<BOSSResponse> {
        try {
            const element = await waitForElement(params.selector);
            if (element) {
                (element as HTMLElement).click();
                return { success: true };
            }
            return { success: false, error: '元素未找到' };
        } catch (error: any) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 输入文本
     */
    private async inputText(params: { selector: string; text: string }): Promise<BOSSResponse> {
        try {
            const element = await waitForElement(params.selector);
            if (element && element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement) {
                element.value = params.text;
                element.dispatchEvent(new Event('input', { bubbles: true }));
                return { success: true };
            }
            return { success: false, error: '输入元素未找到' };
        } catch (error: any) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 截图
     */
    private async takeScreenshot(): Promise<BOSSResponse> {
        try {
            // 使用html2canvas库截图
            // 这里需要引入html2canvas库
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            // 实现截图逻辑
            return { success: true, data: { message: '截图功能需要引入html2canvas库' } };
        } catch (error: any) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 执行JavaScript代码
     */
    private async evaluateScript(params: { script: string }): Promise<BOSSResponse> {
        try {
            const result = eval(params.script);
            return { success: true, data: result };
        } catch (error: any) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 等待
     */
    private async wait(params: { timeout: number; selector?: string }): Promise<BOSSResponse> {
        try {
            if (params.selector) {
                await waitForElement(params.selector, params.timeout);
            } else {
                await delay(params.timeout);
            }
            return { success: true };
        } catch (error: any) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 获取文本
     */
    private async getText(params: { selector: string }): Promise<BOSSResponse> {
        try {
            const element = await waitForElement(params.selector);
            if (element) {
                return { success: true, data: element.textContent?.trim() || '' };
            }
            return { success: false, error: '元素未找到' };
        } catch (error: any) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 获取HTML
     */
    private async getHTML(params: { selector?: string }): Promise<BOSSResponse> {
        try {
            if (params.selector) {
                const element = await waitForElement(params.selector);
                if (element) {
                    return { success: true, data: element.innerHTML };
                }
                return { success: false, error: '元素未找到' };
            }
            return { success: true, data: document.documentElement.outerHTML };
        } catch (error: any) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 检查是否在搜索页面
     */
    private isOnSearchPage(): boolean {
        // 招聘者搜索页面：/web/chat/search
        // 求职者搜索页面：/web/geek/jobs（不适用于招聘者）
        return window.location.pathname.includes('/web/chat/search') ||
               window.location.pathname.includes('/web/geek/jobs');     // 兼容旧路径
    }

    /**
     * 检查是否在消息页面
     * 只检查消息列表页面，不包括搜索页面
     */
    private isOnMessagesPage(): boolean {
        const pathname = window.location.pathname;
        // 消息列表页面：/web/chat/index 或 /web/chat（但不包括 /web/chat/search）
        return (pathname === '/web/chat/index') || 
               pathname.includes('/web/geek/chat');
    }
}

