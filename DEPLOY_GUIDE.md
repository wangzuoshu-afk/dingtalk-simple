# 部署指南 - 超详细版

## 第一步：上传到GitHub（5分钟）

### 1.1 删除旧仓库（如果有）

1. 访问 https://github.com/wangzuoshu-afk/dingtalk-ai-assistant
2. 点击 Settings
3. 滚动到最底部 Danger Zone
4. 点击 Delete this repository
5. 输入仓库名确认删除

### 1.2 创建新仓库

1. 访问 https://github.com/new
2. 仓库名：`dingtalk-simple`
3. 选择 Public
4. 不要勾选 "Add a README file"
5. 点击 Create repository

### 1.3 上传文件

1. 在新仓库页面，点击 "uploading an existing file"
2. 下载并解压 `dingtalk-simple.zip`
3. 将以下文件拖拽到GitHub：
   - `app.py`
   - `requirements.txt`
   - `Procfile`
   - `README.md`
4. 提交信息：`初始提交`
5. 点击 Commit changes

---

## 第二步：在Railway部署（5分钟）

### 2.1 删除旧项目

1. 访问 https://railway.app
2. 找到之前的项目
3. 进入 Settings
4. 删除项目

### 2.2 创建新项目

1. 点击 New Project
2. 选择 Deploy from GitHub repo
3. 选择 `dingtalk-simple` 仓库
4. 等待自动部署（约2分钟）

### 2.3 配置环境变量

1. 点击项目进入详情
2. 点击顶部 Settings 标签
3. 点击左侧 Shared Variables
4. 点击 production 展开
5. 添加环境变量：

**变量1：QWEN_API_KEY**
- 变量名：`QWEN_API_KEY`
- 变量值：您的通义千问API密钥（以 `sk-` 开头）
- 点击 Add

**变量2：DINGTALK_APP_SECRET**（可选）
- 变量名：`DINGTALK_APP_SECRET`
- 变量值：稍后从钉钉获取
- 点击 Add

6. 点击顶部的 Deploy 按钮
7. 等待重新部署（约2分钟）

### 2.4 生成公网域名

1. 关闭 Settings 页面
2. 点击 web 服务卡片
3. 点击 Settings 标签
4. 找到 Networking 或 Domains 部分
5. 点击 Generate Domain
6. 复制生成的域名（例如：`dingtalk-simple-production.up.railway.app`）

### 2.5 测试服务

在浏览器访问：`https://你的域名/health`

如果显示 "OK"，说明部署成功！

---

## 第三步：配置钉钉机器人（5分钟）

### 3.1 创建钉钉机器人

1. 打开钉钉，进入一个群聊
2. 点击群设置（右上角...）
3. 选择"智能群助手"
4. 点击"添加机器人"
5. 选择"自定义"机器人
6. 点击"添加"

### 3.2 配置机器人

1. **机器人名字**：输入 `AI助手`
2. **安全设置**：选择"加签"
3. 复制显示的 **SEC开头的密钥**
4. **消息接收模式**：选择"Outgoing机制"
5. **POST地址**：输入 `https://你的Railway域名/webhook`
   - 例如：`https://dingtalk-simple-production.up.railway.app/webhook`
6. 点击"完成"

### 3.3 更新Railway环境变量

1. 返回Railway
2. 进入 Settings → Shared Variables → production
3. 找到 `DINGTALK_APP_SECRET` 变量
4. 将刚才复制的SEC密钥填入
5. 点击 Deploy 重新部署

---

## 第四步：测试（1分钟）

### 4.1 在钉钉群中测试

发送消息：
```
@AI助手 你好
```

如果机器人回复了，说明成功！🎉

### 4.2 更多测试

```
@AI助手 什么是人工智能？
@AI助手 帮我写一段Python代码
@AI助手 今天天气怎么样？
```

---

## 常见问题

### Q1: 机器人没有回复

**检查清单**：
1. Railway部署是否成功？（访问 `/health` 应该显示 OK）
2. 环境变量是否正确？（特别是 QWEN_API_KEY）
3. 钉钉机器人的POST地址是否正确？（必须以 `/webhook` 结尾）
4. 是否@了机器人？

### Q2: 提示API错误

**原因**：通义千问API密钥错误或余额不足

**解决**：
1. 检查API密钥是否正确
2. 访问 https://dashscope.console.aliyun.com/ 查看余额

### Q3: Railway部署失败

**原因**：文件结构不对或依赖包有问题

**解决**：
1. 确保 `app.py`、`requirements.txt`、`Procfile` 都在根目录
2. 查看 Railway 的部署日志

### Q4: 签名验证失败

**原因**：DINGTALK_APP_SECRET 不正确

**解决**：
1. 重新复制钉钉机器人的SEC密钥
2. 更新Railway环境变量
3. 重新部署

---

## 成功标志

✅ Railway显示部署成功（绿色✓）
✅ 访问 `/health` 显示 "OK"
✅ 在钉钉群@机器人能收到回复

---

## 需要帮助？

如果遇到问题：
1. 查看Railway的部署日志
2. 检查环境变量是否正确
3. 确认钉钉机器人配置是否正确

祝您部署顺利！🚀
