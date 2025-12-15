/**
 * BOSS插件共享类型定义
 */

// BOSS操作命令类型
export type BOSSCommandType = 
    | 'search_candidates'
    | 'get_resume_detail'
    | 'send_message'
    | 'reply_message'
    | 'get_unread_messages'
    | 'sync_resume'
    | 'navigate'
    | 'click'
    | 'input'
    | 'screenshot'
    | 'evaluate'
    | 'wait'
    | 'get_text'
    | 'get_html'
    | 'check_login_status'
    | 'ping';

// BOSS命令接口
export interface BOSSCommand {
    type: BOSSCommandType;
    params: Record<string, any>;
    messageId?: string;
    timestamp?: number;
}

// BOSS响应接口
export interface BOSSResponse {
    success: boolean;
    data?: any;
    error?: string;
    messageId?: string;
    timestamp?: number;
}

// 候选人信息接口
export interface CandidateInfo {
    name: string;
    position: string;
    company: string;
    salary: string;
    location: string;
    resumeId: string;
    resumeUrl?: string;
    experience?: string;
    education?: string;
    skills?: string[];
}

// 消息信息接口
export interface MessageInfo {
    resumeId: string;
    name: string;
    lastMessage: string;
    time: string;
    link: string;
    unreadCount?: number;
}

// 简历详情接口
export interface ResumeDetail {
    name: string;
    position: string;
    experience: string;
    education: string;
    skills: string[];
    workExperience: WorkExperience[];
    projects: Project[];
    bossResumeId: string;
    bossUrl: string;
}

// 工作经历接口
export interface WorkExperience {
    company: string;
    position: string;
    duration: string;
    description: string;
}

// 项目经历接口
export interface Project {
    name: string;
    description: string;
    duration: string;
}

// 搜索参数接口
export interface SearchParams {
    keywords: string;
    filters?: {
        experience?: string;
        education?: string;
        salary?: string;
        location?: string;
    };
    limit?: number;
}

// 插件状态接口
export interface PluginStatus {
    isConnected: boolean;
    isLoggedIn: boolean;
    currentPage: string;
    lastActivity?: number;
}

// 通知类型
export interface BOSSPageNotification {
    type: 'boss-page-ready' | 'boss-page-closed';
    url?: string;
    ready?: boolean;
}

// 页面间消息接口
export interface PageMessage {
    source: 'resume-mate-system' | 'boss-plugin' | 'resume-mate-extension';
    command?: BOSSCommand;
    response?: BOSSResponse;
    notification?: BOSSPageNotification;
    messageId?: string;
    timestamp: number;
}

