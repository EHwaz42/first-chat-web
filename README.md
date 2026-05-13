# 智能文件传输系统

基于 AI 的智能网页文件管理系统，支持管理员上传管理文件、用户通过 AI 聊天获取所需文件。

## 快速启动

```bash
cd /opt/file_chat2
./run.sh
```

浏览器访问 `http://localhost:8000`

## 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |

## 功能

**管理员**
- 文件上传 / 删除（支持 docx、xlsx、pptx、pdf 等所有格式）
- 用户增删管理
- AI API 配置（OpenAI 兼容接口 / Ollama 本地模型）
- 文件预览（文本文件显示内容，二进制文件显示元信息并支持下载）

**用户**
- 与 AI 智能聊天，获取文件推荐
- 文件列表浏览、预览、下载
- AI 回复中直接点击下载按钮获取推荐文件

## API 配置示例

| 提供商 | Base URL | 模型名 |
|--------|----------|--------|
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| OpenAI | `https://api.openai.com/v1` | `gpt-3.5-turbo` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-turbo` |
| Ollama | `http://localhost:11434` | `llama3` |

## 技术栈

- 后端：Python FastAPI + SQLite + JWT
- 前端：原生 HTML/JS/CSS（无构建工具）
- AI：OpenAI 兼容接口 + Ollama
