#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
钉钉AI助手 - 极简版（支持Token验证）
使用通义千问qwen-plus模型
"""

from flask import Flask, request, jsonify
import requests
import hmac
import hashlib
import base64
import time
import os
import json

app = Flask(__name__)

# 配置
QWEN_API_KEY = os.environ.get('QWEN_API_KEY', '')
DINGTALK_APP_KEY = os.environ.get('DINGTALK_APP_KEY', '')
DINGTALK_APP_SECRET = os.environ.get('DINGTALK_APP_SECRET', '')
DINGTALK_TOKEN = os.environ.get('DINGTALK_TOKEN', '')


def verify_signature(timestamp, sign):
    """验证钉钉签名"""
    if not DINGTALK_APP_SECRET:
        return True
    
    secret = DINGTALK_APP_SECRET
    secret_enc = secret.encode('utf-8')
    string_to_sign = '{}\n{}'.format(timestamp, secret)
    string_to_sign_enc = string_to_sign.encode('utf-8')
    hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
    sign_calculated = base64.b64encode(hmac_code).decode('utf-8')
    
    return sign == sign_calculated


def call_qwen(question):
    """调用通义千问API"""
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    
    headers = {
        "Authorization": f"Bearer {QWEN_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "qwen-plus",
        "input": {
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个智能助手，请用简洁、专业的方式回答问题。"
                },
                {
                    "role": "user",
                    "content": question
                }
            ]
        },
        "parameters": {
            "result_format": "message"
        }
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        
        if result.get('output') and result['output'].get('choices'):
            answer = result['output']['choices'][0]['message']['content']
            return answer
        else:
            return "抱歉，我暂时无法回答这个问题。"
    
    except Exception as e:
        print(f"调用通义千问API失败: {str(e)}")
        return f"抱歉，服务暂时不可用: {str(e)}"


def send_dingtalk_message(webhook_url, content):
    """发送钉钉消息"""
    data = {
        "msgtype": "text",
        "text": {
            "content": content
        }
    }
    
    try:
        response = requests.post(webhook_url, json=data, timeout=10)
        return response.json()
    except Exception as e:
        print(f"发送钉钉消息失败: {str(e)}")
        return None


@app.route('/health', methods=['GET'])
def health():
    """健康检查"""
    return 'OK', 200


@app.route('/webhook', methods=['POST'])
def webhook():
    """处理钉钉机器人消息"""
    try:
        # 验证Token
        token = request.args.get('token', '')
        if DINGTALK_TOKEN and token != DINGTALK_TOKEN:
            print(f"Token验证失败: 收到={token}, 期望={DINGTALK_TOKEN}")
            return jsonify({"error": "Invalid token"}), 403
        
        # 获取请求数据
        data = request.json
        
        # 验证签名
        timestamp = request.headers.get('timestamp', '')
        sign = request.headers.get('sign', '')
        
        if not verify_signature(timestamp, sign):
            return jsonify({"error": "Invalid signature"}), 403
        
        # 获取消息内容
        if 'text' not in data or 'content' not in data['text']:
            return jsonify({"msg": "ok"}), 200
        
        content = data['text']['content'].strip()
        
        # 移除@机器人的部分
        if content.startswith('@'):
            parts = content.split(' ', 1)
            if len(parts) > 1:
                content = parts[1].strip()
            else:
                content = ""
        
        # 如果内容为空，返回帮助信息
        if not content:
            reply = "你好！我是AI助手，有什么可以帮助你的吗？\n\n使用方法：@我 然后输入你的问题"
        else:
            # 调用通义千问
            print(f"收到问题: {content}")
            reply = call_qwen(content)
            print(f"回复: {reply}")
        
        # 返回回复
        return jsonify({
            "msgtype": "text",
            "text": {
                "content": reply
            }
        }), 200
    
    except Exception as e:
        print(f"处理消息失败: {str(e)}")
        return jsonify({
            "msgtype": "text",
            "text": {
                "content": f"抱歉，处理消息时出错了: {str(e)}"
            }
        }), 200


@app.route('/', methods=['GET'])
def index():
    """首页"""
    return """
    <html>
    <head><title>钉钉AI助手</title></head>
    <body>
        <h1>钉钉AI助手 - 极简版</h1>
        <p>使用通义千问qwen-plus模型</p>
        <p>状态: 运行中 ✓</p>
        <hr>
        <h2>使用方法</h2>
        <ol>
            <li>在钉钉群中添加此机器人</li>
            <li>@机器人 然后输入你的问题</li>
            <li>机器人会自动回复</li>
        </ol>
        <hr>
        <h2>配置说明</h2>
        <p><strong>POST地址</strong>: https://你的域名/webhook?token=你的token</p>
        <p><strong>Token</strong>: 在Railway环境变量中设置的DINGTALK_TOKEN</p>
    </body>
    </html>
    """, 200


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
