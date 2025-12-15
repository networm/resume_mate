/**
 * BOSS指令解析器
 * 从AI响应中解析BOSS操作指令
 */

export interface BOSSInstruction {
  type: 'boss_search' | 'boss_get_messages' | 'boss_send_message';
  params: {
    keywords?: string;
    filters?: any;
    limit?: number;
    resumeId?: string;
    message?: string;
  };
}

export class BOSSInstructionParser {
  /**
   * 从AI响应中解析指令
   * 优先解析JSON格式，如果失败则尝试自然语言解析
   */
  static parseInstructions(content: string): BOSSInstruction[] {
    const instructions: BOSSInstruction[] = [];
    
    // 方法1：尝试解析JSON代码块格式的指令
    try {
      const jsonBlockMatch = content.match(/```json\s*([\s\S]*?)\s*```/);
      if (jsonBlockMatch) {
        const json = JSON.parse(jsonBlockMatch[1]);
        if (json.instructions && Array.isArray(json.instructions)) {
          return this.validateInstructions(json.instructions);
        }
        // 如果直接是指令对象
        if (json.type && this.isValidInstructionType(json.type)) {
          return [this.validateInstruction(json)];
        }
      }
    } catch (e) {
      // JSON解析失败，继续尝试其他方法
    }
    
    // 方法2：尝试解析内联JSON指令
    try {
      const inlineMatch = content.match(/\{"instructions":\s*\[[\s\S]*?\]\}/);
      if (inlineMatch) {
        const json = JSON.parse(inlineMatch[0]);
        if (json.instructions && Array.isArray(json.instructions)) {
          return this.validateInstructions(json.instructions);
        }
      }
    } catch (e) {
      // 继续尝试自然语言解析
    }
    
    // 方法3：尝试解析单个指令对象
    try {
      const singleInstructionMatch = content.match(/\{"type":\s*"boss_\w+",\s*"params":\s*\{[^}]*\}\}/);
      if (singleInstructionMatch) {
        const instruction = JSON.parse(singleInstructionMatch[0]);
        if (this.isValidInstruction(instruction)) {
          return [this.validateInstruction(instruction)];
        }
      }
    } catch (e) {
      // 继续尝试自然语言解析
    }
    
    // 方法4：自然语言解析（备选方案）
    const naturalLanguageInstructions = this.parseNaturalLanguage(content);
    if (naturalLanguageInstructions.length > 0) {
      return naturalLanguageInstructions;
    }
    
    return instructions;
  }
  
  /**
   * 验证指令数组
   */
  private static validateInstructions(instructions: any[]): BOSSInstruction[] {
    const validInstructions: BOSSInstruction[] = [];
    for (const instruction of instructions) {
      if (this.isValidInstruction(instruction)) {
        validInstructions.push(this.validateInstruction(instruction));
      }
    }
    return validInstructions;
  }
  
  /**
   * 验证单个指令
   */
  private static validateInstruction(instruction: any): BOSSInstruction {
    return {
      type: instruction.type,
      params: instruction.params || {}
    };
  }
  
  /**
   * 检查指令是否有效
   */
  private static isValidInstruction(instruction: any): boolean {
    return (
      instruction &&
      typeof instruction === 'object' &&
      this.isValidInstructionType(instruction.type) &&
      (instruction.params === undefined || typeof instruction.params === 'object')
    );
  }
  
  /**
   * 检查指令类型是否有效
   */
  private static isValidInstructionType(type: string): boolean {
    return ['boss_search', 'boss_get_messages', 'boss_send_message'].includes(type);
  }
  
  /**
   * 自然语言解析（备选方案）
   * 更严格的解析：必须包含明确的BOSS操作指示
   */
  private static parseNaturalLanguage(content: string): BOSSInstruction[] {
    const instructions: BOSSInstruction[] = [];
    
    // 首先检查是否包含明确的BOSS操作指示
    // 如果没有明确的BOSS指示，不进行自然语言解析，避免误判RAG查询
    const hasExplicitBossIndicator = /(?:在|上|打开|去)(?:.*?)(?:boss|直聘)/i.test(content) ||
                                      /(?:boss|直聘)(?:.*?)(?:搜索|查找|找)/i.test(content);
    
    if (!hasExplicitBossIndicator) {
      // 如果没有明确的BOSS指示，不解析，避免误判
      return instructions;
    }
    
    // 检测搜索指令（必须在有明确BOSS指示的情况下）
    // 匹配模式：在BOSS/直聘上搜索/查找 + 关键词
    const searchPatterns = [
      /(?:在BOSS|BOSS上|在直聘|直聘上)(?:.*?)(?:搜索|查找|找|检索)(?:.*?)([^，。！？\n]+)/i,
      /(?:搜索|查找|找|检索)(?:.*?)(?:候选人|简历|工程师|开发|设计师|程序员|前端|后端|Java|Python|Golang|golang|Go|go)(?:.*?)(?:在BOSS|BOSS上|在直聘|直聘上)/i,
      // 只有在明确提到BOSS的情况下才匹配通用搜索模式
      /(?:在BOSS|BOSS上|在直聘|直聘上)(?:.*?)(?:搜索|查找|找)(?:.*?)(?:候选人|简历|工程师|开发|设计师|程序员)(?:.*?)([^，。！？\n]+)/i
    ];
    
    for (const pattern of searchPatterns) {
      const match = content.match(pattern);
      if (match && match[1]) {
        const keywords = match[1].trim()
          .replace(/[，。！？\n]/g, '')
          .replace(/候选人|简历|工程师|开发|设计师|程序员/g, '')
          .trim();
        
        if (keywords.length > 0) {
          instructions.push({
            type: 'boss_search',
            params: {
              keywords: keywords,
              limit: 10
            }
          });
          break; // 只匹配第一个
        }
      }
    }
    
    // 检测获取未读消息指令（必须明确提到BOSS）
    if (content.match(/(?:获取|查看|检查|读取)(?:.*?)(?:未读|消息|聊天记录)(?:.*?)(?:在BOSS|BOSS上|在直聘|直聘上)/i) ||
        content.match(/(?:BOSS|boss|直聘)(?:.*?)(?:未读|消息)/i)) {
      instructions.push({
        type: 'boss_get_messages',
        params: {}
      });
    }
    
    // 检测发送消息指令（必须明确提到BOSS）
    const sendMessagePattern = /(?:在BOSS|BOSS上|在直聘|直聘上)(?:.*?)(?:发送|回复|给)(?:.*?)(?:消息|信息|打招呼)(?:.*?)"([^"]+)"|'([^']+)'/i;
    const sendMatch = content.match(sendMessagePattern);
    if (sendMatch) {
      const messageText = sendMatch[1] || sendMatch[2];
      // 注意：自然语言解析无法获取resumeId，需要用户手动指定
      // 这里只提取消息内容，resumeId需要在执行时由用户提供
      if (messageText) {
        instructions.push({
          type: 'boss_send_message',
          params: {
            message: messageText
          }
        });
      }
    }
    
    return instructions;
  }
  
  /**
   * 检查内容是否可能包含指令
   * 用于快速判断是否需要解析
   * 更严格的判断：必须包含明确的BOSS操作指示
   */
  static mightContainInstructions(content: string): boolean {
    // 检查是否包含JSON代码块
    if (content.includes('```json') || content.includes('{"instructions"')) {
      return true;
    }
    
    // 检查是否包含明确的BOSS操作指示（更严格）
    // 必须包含"BOSS"、"直聘"等明确指示，或者明确的BOSS操作关键词组合
    const explicitBossIndicators = [
      /在boss/i,
      /在直聘/i,
      /boss上/i,
      /直聘上/i,
      /打开boss/i,
      /打开直聘/i,
      /去boss/i,
      /去直聘/i,
      /未读消息/i,
      /boss.*?搜索/i,
      /boss.*?查找/i,
      /直聘.*?搜索/i,
      /直聘.*?查找/i
    ];
    
    // 如果包含明确的BOSS指示，返回true
    if (explicitBossIndicators.some(pattern => pattern.test(content))) {
      return true;
    }
    
    // 检查是否包含JSON格式的指令（即使没有明确的BOSS指示）
    if (content.includes('{"type":"boss_') || content.includes('"boss_search"') || 
        content.includes('"boss_get_messages"') || content.includes('"boss_send_message"')) {
      return true;
    }
    
    // 默认返回false，避免误判普通RAG查询
    return false;
  }

  /**
   * 将指令转换为友好的中文提示
   */
  static instructionToFriendlyText(instruction: BOSSInstruction): string {
    switch (instruction.type) {
      case 'boss_search':
        const keywords = instruction.params.keywords || '';
        return `正在让BOSS搜索"${keywords}"相关的候选人`;
      
      case 'boss_get_messages':
        return '正在让BOSS获取未读消息';
      
      case 'boss_send_message':
        const message = instruction.params.message || '';
        const resumeId = instruction.params.resumeId || '';
        if (resumeId) {
          return `正在让BOSS向简历ID ${resumeId} 发送消息：${message}`;
        }
        return `正在让BOSS发送消息：${message}`;
      
      default:
        return '正在让BOSS执行操作';
    }
  }

  /**
   * 将指令数组转换为友好的中文提示
   */
  static instructionsToFriendlyText(instructions: BOSSInstruction[]): string {
    if (instructions.length === 0) {
      return '';
    }
    
    if (instructions.length === 1) {
      return this.instructionToFriendlyText(instructions[0]);
    }
    
    // 多个指令
    const texts = instructions.map(inst => this.instructionToFriendlyText(inst));
    return `正在让BOSS执行以下操作：\n${texts.map((text, index) => `${index + 1}. ${text}`).join('\n')}`;
  }

  /**
   * 从内容中移除JSON指令代码块，替换为友好提示
   */
  static replaceInstructionsWithFriendlyText(content: string): string {
    let result = content;
    
    // 尝试解析指令
    const instructions = this.parseInstructions(content);
    if (instructions.length === 0) {
      return content;
    }
    
    const friendlyText = this.instructionsToFriendlyText(instructions);
    
    // 替换JSON代码块
    result = result.replace(/```json\s*([\s\S]*?)\s*```/g, (match, jsonContent) => {
      try {
        const json = JSON.parse(jsonContent);
        if (json.instructions || (json.type && this.isValidInstructionType(json.type))) {
          return `\n\n${friendlyText}\n`;
        }
      } catch (e) {
        // 不是指令JSON，保留原内容
      }
      return match;
    });
    
    // 替换内联JSON指令
    result = result.replace(/\{"instructions":\s*\[[\s\S]*?\]\}/, () => {
      return friendlyText;
    });
    
    // 替换单个指令对象
    result = result.replace(/\{"type":\s*"boss_\w+",\s*"params":\s*\{[^}]*\}\}/g, () => {
      return friendlyText;
    });
    
    return result;
  }
}