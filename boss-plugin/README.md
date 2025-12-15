# BOSS智能招聘助手 - 浏览器插件

## 项目结构

```
boss-plugin/
├── src/
│   ├── content-script.ts    # 内容脚本（注入到BOSS页面）
│   ├── background.ts        # 后台服务
│   ├── popup.tsx           # 弹窗界面
│   ├── popup.html          # 弹窗HTML模板
│   └── controllers/        # 控制器
│       └── BOSSController.ts
├── manifest.json           # 扩展配置
├── package.json           # 依赖配置
├── tsconfig.json          # TypeScript配置
├── webpack.config.js      # Webpack构建配置
└── README.md             # 说明文档
```

## 安装和构建

### 1. 安装依赖

```bash
cd boss-plugin
npm install
```

### 2. 构建插件

```bash
# 开发模式（监听文件变化）
npm run dev

# 生产模式
npm run build
```

### 3. 加载插件到浏览器

1. 打开Chrome浏览器
2. 访问 `chrome://extensions/`
3. 开启"开发者模式"
4. 点击"加载已解压的扩展程序"
5. 选择 `boss-plugin/dist` 目录

## 功能说明

### 核心功能

1. **搜索候选人** - 在BOSS直聘中搜索候选人
2. **获取简历详情** - 获取候选人简历详细信息
3. **发送消息** - 向候选人发送消息
4. **回复消息** - 回复候选人的消息
5. **获取未读消息** - 获取未读消息列表

### 使用方法

1. 在BOSS直聘页面登录您的账号
2. 点击浏览器工具栏中的插件图标
3. 在弹窗中选择要执行的操作
4. 操作结果会实时显示在BOSS页面中

## 开发说明

### 技术栈

- TypeScript
- React
- Webpack
- Chrome Extension API

### 目录结构说明

- `content-script.ts` - 注入到BOSS页面的脚本，负责执行实际操作
- `background.ts` - 后台服务，处理扩展级别的通信
- `popup.tsx` - 用户界面，提供操作入口
- `controllers/BOSSController.ts` - BOSS操作控制器

### 通信机制

插件使用以下通信方式：

1. **Content Script ↔ Background** - 通过 `chrome.runtime.sendMessage`
2. **Content Script ↔ Main Page** - 通过 `window.postMessage`
3. **Background ↔ Popup** - 通过 `chrome.runtime.sendMessage`

### 共享代码

插件使用 `shared/` 目录中的共享代码：

- `shared/types/` - 类型定义
- `shared/utils/` - 工具函数

## 注意事项

1. 插件需要访问BOSS直聘网站，请在manifest.json中配置正确的权限
2. 首次使用时需要在BOSS页面手动登录
3. 操作过程中请保持BOSS页面打开
4. 部分功能可能需要用户手动确认

## 许可证

MIT License

