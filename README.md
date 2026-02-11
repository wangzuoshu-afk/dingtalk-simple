# 钉钉AI助手 - 极简版

一个超级简单的钉钉机器人，使用通义千问qwen-plus模型回答问题。

## 功能

- ✅ 接收钉钉群消息
- ✅ 调用通义千问qwen-plus回答问题
- ✅ 返回答案到钉钉群

## 部署步骤

### 1. 上传到GitHub

将所有文件上传到GitHub仓库。

### 2. 在Railway部署

1. 访问 https://railway.app
2. 用GitHub登录
3. 创建新项目
4. 选择GitHub仓库
5. 添加环境变量：
   - `QWEN_API_KEY` - 通义千问API密钥
   - `DINGTALK_APP_KEY` - 钉钉AppKey（可选）
   - `DINGTALK_APP_SECRET` - 钉钉AppSecret（可选）
6. 等待部署完成
7. 生成公网域名

### 3. 配置钉钉机器人

1. 在钉钉群中添加自定义机器人
2. 安全设置选择"加签"
3. 将AppSecret填入Railway环境变量
4. 将Railway生成的域名 + `/webhook` 填入钉钉机器人配置
   - 例如：`https://your-app.railway.app/webhook`
5. 完成！

## 使用方法

在钉钉群中：
```
@AI助手 你好
@AI助手 什么是人工智能？
@AI助手 帮我写一段Python代码
```

## 文件说明

- `app.py` - 主程序（150行）
- `requirements.txt` - Python依赖包（只有3个）
- `Procfile` - Railway启动配置
- `README.md` - 说明文档

## 特点

- 🚀 超级简单，只有3个依赖包
- ⚡ 部署快速，5分钟完成
- 🔒 支持钉钉签名验证
- 🤖 使用通义千问qwen-plus模型
- 💯 代码简洁，易于理解和修改

## 环境变量

| 变量名 | 必需 | 说明 |
|--------|------|------|
| QWEN_API_KEY | ✅ | 通义千问API密钥 |
| DINGTALK_APP_KEY | ⭕ | 钉钉AppKey（可选） |
| DINGTALK_APP_SECRET | ⭕ | 钉钉AppSecret（用于签名验证） |
| PORT | ⭕ | 端口号（Railway自动设置） |

## 技术栈

- Python 3.11
- Flask 3.0
- 通义千问API
- Railway部署

## 许可

MIT License
