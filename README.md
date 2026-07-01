# AlphaRadar

Telegram 群组监控工具，支持 AI 总结、关键词告警、实时监控。基于 Gradio 构建 Web 界面，使用 Telethon 读取 Telegram 消息。

## 功能特性

### 核心功能
- **Telegram 登录** - 支持手机号 + 验证码 + 两步验证密码登录
- **群组管理** - 查看所有已加入群组，选择要监控的群组
- **实时监控** - 监听新消息，自动保存到 SQLite 数据库
- **AI 总结** - 使用 DeepSeek/GLM/GPT 等模型总结未读消息
- **关键词告警** - 检测 airdrop、scam、hack 等关键词并告警

### 界面功能（8 个标签页）
1. **Settings** - 配置 Telegram API、AI 模型、代理设置
2. **Login** - Telegram 登录和会话管理
3. **Groups** - 群组列表和监控管理
4. **Monitor** - 实时消息监控
5. **AI Summary** - AI 总结未读消息
6. **Search** - 按关键词/日期/发送者搜索消息
7. **Export** - 导出消息为 CSV/JSON/Markdown
8. **Analytics** - 消息统计图表

## 环境要求

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) 包管理器
- Telegram API 凭证（从 [my.telegram.org](https://my.telegram.org) 获取）
- 网络代理（如需访问 Telegram）

## 快速开始

### 1. 克隆项目并安装依赖

```bash
cd AlphaRadar
uv sync
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# Telegram API 凭证（必填）
TG_API_ID=你的API_ID
TG_API_HASH=你的API_HASH

# 代理设置（可选，用于访问 Telegram）
TG_PROXY=socks5://127.0.0.1:7890

# 会话文件名
TG_SESSION_NAME=sessions/alpha_radar

# 要监控的群组 ID（逗号分隔）
TG_TARGET_CHAT_IDS=-1001234567890,-1009876543210

# 关键词告警（逗号分隔）
ALERT_KEYWORDS=airdrop,whitelist,listing,launch,partnership,hack,scam,rug,funding

# 数据库路径
DB_PATH=data/alpha_radar.sqlite3

# AI API 设置（OpenAI 兼容接口）
AI_API_BASE=https://api.edgefn.net/v1
AI_API_KEY=你的API_KEY
AI_MODEL_ID=DeepSeek-V4-Flash
```

### 3. 启动 Web 界面

```bash
uv run python scripts/app.py
```

打开浏览器访问 `http://localhost:7860`

## 使用指南

### 首次使用

1. **配置 API** - 在 Settings 页面填入 Telegram API ID/Hash 和 AI API Key
2. **登录** - 在 Login 页面输入手机号，获取验证码并输入（如开启了两步验证还需输入密码）
3. **选择群组** - 在 Groups 页面点击 "Refresh Groups" 获取群组列表，勾选要监控的群组，点击 "Add to Monitor"
4. **开始监控** - 在 Monitor 页面点击 "Start Monitoring"

### AI 总结

1. 在 AI Summary 页面点击 "Refresh Chat List" 刷新群组列表
2. 选择要总结的群组
3. 可选：修改自定义提示词
4. 点击 "Summarize" 开始总结
5. 总结完成后自动标记为已读

### 搜索消息

1. 在 Search 页面选择群组（或 All）
2. 输入关键词、发送者、日期范围
3. 点击 "Search" 查看结果

### 导出数据

1. 在 Export 页面选择群组和日期范围
2. 选择导出格式（CSV/JSON/Markdown）
3. 点击 "Export" 下载文件

### 数据统计

1. 在 Analytics 页面选择群组和日期范围
2. 点击 "Generate Analytics" 查看统计图表

## CLI 命令

除了 Web 界面，也支持命令行操作：

```bash
# 登录
uv run python scripts/login.py

# 列出对话
uv run python scripts/list_dialogs.py --limit 30

# 拉取历史消息
uv run python scripts/fetch_history.py --chat-id -1001234567890 --limit 100

# 实时监控
uv run python scripts/monitor.py

# 定时任务（每小时总结）
uv run python scripts/scheduler.py
```

## 项目结构

```
AlphaRadar/
├── pyproject.toml              # 项目配置和依赖
├── README.md                   # 项目文档
├── .env.example                # 环境变量模板
├── .env                        # 环境变量（不提交）
├── .gitignore                  # Git 忽略规则
├── src/alpha_radar/
│   ├── __init__.py             # 包初始化
│   ├── config.py               # 配置加载
│   ├── db.py                   # SQLite 数据库操作
│   ├── telegram_client.py      # Telethon 客户端封装
│   ├── keywords.py             # 关键词匹配
│   ├── summarizer.py           # AI 总结功能
│   ├── client_manager.py       # 共享客户端管理
│   ├── gui.py                  # Gradio 主界面
│   ├── gui_tabs/               # 各标签页模块
│   │   ├── settings.py         # 设置页面
│   │   ├── login.py            # 登录页面
│   │   ├── groups.py           # 群组管理页面
│   │   ├── monitor.py          # 实时监控页面
│   │   ├── summarize.py        # AI 总结页面
│   │   ├── search.py           # 搜索页面
│   │   ├── export.py           # 导出页面
│   │   └── analytics.py        # 数据分析页面
│   └── cli.py                  # CLI 命令实现
├── scripts/
│   ├── app.py                  # Web 界面启动入口
│   ├── login.py                # CLI 登录
│   ├── list_dialogs.py         # CLI 列出对话
│   ├── fetch_history.py        # CLI 拉取历史
│   ├── monitor.py              # CLI 实时监控
│   └── scheduler.py            # 定时任务
├── sessions/                   # Telegram 会话文件
├── data/                       # 数据库和导出文件
│   └── alpha_radar.sqlite3
└── .venv/                      # Python 虚拟环境
```

## 数据库结构

### messages 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| chat_id | INTEGER | 群组 ID |
| chat_title | TEXT | 群组名称 |
| message_id | INTEGER | 消息 ID |
| sender_id | INTEGER | 发送者 ID |
| sender_username | TEXT | 发送者用户名 |
| sender_name | TEXT | 发送者显示名称 |
| text | TEXT | 消息内容 |
| date | TEXT | 消息时间（ISO 格式） |
| reply_to_msg_id | INTEGER | 回复的消息 ID |
| raw_json | TEXT | 原始消息 JSON |
| created_at | TEXT | 入库时间 |

### alerts 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| chat_id | INTEGER | 群组 ID |
| message_id | INTEGER | 消息 ID |
| keyword | TEXT | 匹配的关键词 |
| text | TEXT | 消息内容 |
| created_at | TEXT | 告警时间 |

## 支持的 AI 模型

- DeepSeek-V4-Flash（默认）
- GLM-5.2
- GPT-4 / GPT-4o
- GPT-3.5-turbo
- Claude-3-opus

所有模型通过 OpenAI 兼容接口调用，可在 Settings 页面配置 API 地址和密钥。

## 常见问题

### Q: 登录失败 "database is locked"

关闭其他正在运行的 AlphaRadar 实例或 CLI 脚本，确保没有其他进程占用 session 文件。

### Q: 连接超时

配置代理：在 `.env` 中设置 `TG_PROXY=socks5://127.0.0.1:7890`

### Q: 监控没有新消息

1. 确认已在 Groups 页面添加群组到监控列表
2. 确认 .env 中的 `TG_TARGET_CHAT_IDS` 已配置
3. 检查群组是否有新消息

### Q: AI 总结失败

1. 检查 AI API Key 是否正确
2. 检查网络连接
3. 在 Settings 页面确认 AI 模型配置

## 安全注意事项

- **永远不要提交 `.env` 文件** - 包含 API 凭证
- **永远不要提交 `*.session` 文件** - 包含登录令牌
- **永远不要提交 `*.sqlite3` 文件** - 包含消息数据
- **保护 API 凭证** - 将其视为密码
- **谨慎使用用户账号登录** - 用户账号拥有完整 Telegram 访问权限
- **考虑会话加密** - Telethon 支持加密 session 文件

## 技术栈

- **Telethon** - Telegram MTProto 客户端
- **Gradio** - Web 界面框架
- **SQLite** - 本地数据库
- **OpenAI API** - AI 总结（兼容接口）
- **uv** - Python 包管理器

## License

MIT
