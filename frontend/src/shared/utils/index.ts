/**
 * 共享工具函数
 */

/**
 * 生成唯一消息ID
 */
export function generateMessageId(): string {
    return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * 验证消息来源
 */
export function isValidOrigin(origin: string, allowedOrigins: string[]): boolean {
    return allowedOrigins.includes(origin);
}

/**
 * 延迟函数
 */
export function delay(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * 等待元素出现
 */
export function waitForElement(
    selector: string,
    timeout: number = 5000,
    interval: number = 100
): Promise<Element | null> {
    return new Promise((resolve) => {
        const startTime = Date.now();
        
        const checkElement = () => {
            const element = document.querySelector(selector);
            if (element) {
                resolve(element);
            } else if (Date.now() - startTime > timeout) {
                resolve(null);
            } else {
                setTimeout(checkElement, interval);
            }
        };
        
        checkElement();
    });
}

/**
 * 等待页面加载完成
 */
export function waitForPageLoad(): Promise<void> {
    return new Promise((resolve) => {
        if (document.readyState === 'complete') {
            resolve();
        } else {
            window.addEventListener('load', () => resolve(), { once: true });
        }
    });
}

/**
 * 安全执行JavaScript代码
 * 注意：此函数使用 Function 构造函数，仅用于特定场景
 */
export function safeEval(code: string): any {
    try {
        // eslint-disable-next-line no-new-func
        return new Function('return ' + code)();
    } catch (error) {
        console.error('执行JavaScript代码失败:', error);
        return null;
    }
}

