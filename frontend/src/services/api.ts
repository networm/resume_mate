import axios from 'axios';

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 10000, // API请求10秒超时
});

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    // 可以在这里添加认证token等
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    console.error('API请求错误:', error);
    return Promise.reject(error);
  }
);


// 类型声明，确保返回的是数据而不是AxiosResponse
declare module 'axios' {
  interface AxiosResponse<T = any> {
    data: T;
  }
}

// 简历相关API
export const resumeAPI = {
  // 获取简历列表
  getResumes: (page: number = 1, size: number = 10): Promise<any> =>
    api.get(`/resumes?page=${page}&size=${size}`),
  
  // 获取单个简历
  getResume: (id: number): Promise<any> =>
    api.get(`/resumes/${id}`),
  
  // 上传简历
  uploadResume: (formData: FormData): Promise<any> =>
    api.post('/resumes/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }),
  
  // 更新简历
  updateResume: (id: number, data: any): Promise<any> =>
    api.put(`/resumes/${id}`, data),
  
  // 删除简历
  deleteResume: (id: number): Promise<any> =>
    api.delete(`/resumes/${id}`),
  
  // 重新处理简历
  reprocessResume: (id: number): Promise<any> =>
    api.post(`/resumes/${id}/reprocess`),
};

// 知识库相关API
export const knowledgeAPI = {
  // 为简历建立索引
  indexResume: (id: number): Promise<any> =>
    api.post(`/knowledge/index/${id}`),
  
  // 为所有简历建立索引
  indexAllResumes: (): Promise<any> =>
    api.post('/knowledge/index-all'),
  
  // 删除简历索引
  removeResumeIndex: (id: number): Promise<any> =>
    api.delete(`/knowledge/index/${id}`),
  
  // 获取知识库统计
  getStats: (): Promise<any> =>
    api.get('/knowledge/stats'),
};

// 搜索相关API
export const searchAPI = {
  // 语义搜索
  semanticSearch: (query: string, limit: number = 10, filters?: any): Promise<any> =>
    api.post('/search/semantic', { query, limit, filters }),
  
  // 关键词搜索
  keywordSearch: (query: string, limit: number = 10, filters?: any): Promise<any> =>
    api.post('/search/keyword', { query, limit, filters }),
  
  // 混合搜索
  hybridSearch: (query: string, limit: number = 10, filters?: any): Promise<any> =>
    api.post('/search/hybrid', { query, limit, filters }),
  
  // 获取搜索建议
  getSuggestions: (query: string, limit: number = 5): Promise<any> =>
    api.get(`/search/suggestions?query=${encodeURIComponent(query)}&limit=${limit}`),
};

// 对话相关API
export const chatAPI = {
  // 创建新会话
  createSession: (title?: string): Promise<any> =>
    api.post('/chat/sessions', { title }),
  
  // 获取会话列表
  getSessions: (limit: number = 20, offset: number = 0): Promise<any> =>
    api.get(`/chat/sessions?limit=${limit}&offset=${offset}`),
  
  // 获取特定会话
  getSession: (sessionId: string): Promise<any> =>
    api.get(`/chat/sessions/${sessionId}`),
  
  // 删除会话
  deleteSession: (sessionId: string): Promise<any> =>
    api.delete(`/chat/sessions/${sessionId}`),
  
  // 发送消息
  sendMessage: (sessionId: string, content: string): Promise<any> =>
    api.post(`/chat/sessions/${sessionId}/messages`, { content }),
  
  // 流式发送消息
  streamMessage: (sessionId: string, content: string): Promise<ReadableStream> => {
    return fetch(`/api/chat/sessions/${sessionId}/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ content }),
    }).then(response => {
      if (!response.ok) {
        throw new Error('流式请求失败');
      }
      if (!response.body) {
        throw new Error('响应体为空');
      }
      return response.body;
    });
  },
  
  // 获取会话消息
  getMessages: (sessionId: string): Promise<any> =>
    api.get(`/chat/sessions/${sessionId}/messages`),
};

// BOSS招聘相关API
export const bossAPI = {
  // 获取BOSS统计信息
  getStats: (): Promise<any> => api.get('/boss/stats'),
  
  // 搜索候选人
  searchCandidates: (data: any): Promise<any> => api.post('/boss/search', data),
  
  // 获取BOSS简历列表
  getResumes: (limit?: number, offset?: number): Promise<any> => 
    api.get(`/boss/resumes?limit=${limit || 20}&offset=${offset || 0}`),
  
  // 获取消息列表
  getMessages: (): Promise<any> => api.get('/boss/messages'),
  
  // 获取操作历史
  getInteractions: (limit?: number, offset?: number): Promise<any> => 
    api.get(`/boss/interactions?limit=${limit || 20}&offset=${offset || 0}`),
  
  // 获取每日报告
  getDailyReport: (date: string): Promise<any> => api.get(`/boss/reports/daily/${date}`),
  
  // 生成报告
  generateReport: (date?: string): Promise<any> => 
    api.post('/boss/reports/generate', null, { params: { report_date: date } }),
  
  // 获取报告范围
  getReportsRange: (startDate: string, endDate: string): Promise<any> => 
    api.get(`/boss/reports/range?start_date=${startDate}&end_date=${endDate}`),
  
  // 获取定时任务
  getTasks: (): Promise<any> => api.get('/boss/tasks'),
  
  // 触发任务
  triggerTask: (jobId: string): Promise<any> => api.post(`/boss/tasks/${jobId}/trigger`),
};

export default api;