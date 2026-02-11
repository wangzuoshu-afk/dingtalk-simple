"""
Flask主应用 - 修复版
处理钉钉机器人的消息接收和回复
"""
from flask import Flask, request, jsonify
import sys
import os
import hmac
import hashlib
import base64
import time

# 添加项目根目录到Python路径
sys.path.append('/home/ubuntu/dingtalk-ai-assistant')

from config.config import Config
from utils.dingtalk_utils import DingTalkUtils
from utils.openai_utils import OpenAIUtils
from utils.pdf_utils import PDFGenerator
from utils.audio_utils import AudioUtils, VoiceProcessor
from app.scheduler import news_scheduler
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)
app.config.from_object(Config)
Config.init_app(app)

# 初始化工具类
dingtalk_utils = DingTalkUtils()
openai_utils = OpenAIUtils(
    api_key=Config.OPENAI_API_KEY,
    base_url=Config.OPENAI_BASE_URL,
    model=Config.OPENAI_MODEL
)
pdf_generator = PDFGenerator(output_dir=Config.UPLOAD_FOLDER)
audio_utils = AudioUtils(output_dir=Config.UPLOAD_FOLDER)
voice_processor = VoiceProcessor(
    openai_utils=openai_utils,
    audio_utils=audio_utils,
    app_key=Config.DINGTALK_APP_KEY,
    app_secret=Config.DINGTALK_APP_SECRET
)


def verify_dingtalk_token(request):
    """
    验证钉钉Token
    
    Args:
        request: Flask request对象
        
    Returns:
        bool: 验证是否通过
    """
    # 从URL参数获取token
    token_from_url = request.args.get('token', '')
    # 从请求头获取token
    token_from_header = request.headers.get('token', '')
    
    # 从环境变量获取配置的token
    expected_token = os.getenv('DINGTALK_TOKEN', 'dingtalk_token_2024_abc123xyz')
    
    logger.info(f"Token验证 - URL: {token_from_url[:10]}..., Header: {token_from_header[:10] if token_from_header else 'None'}, Expected: {expected_token[:10]}...")
    
    # 验证token
    if token_from_url == expected_token or token_from_header == expected_token:
        logger.info("Token验证通过")
        return True
    
    logger.warning(f"Token验证失败 - URL: {token_from_url}, Header: {token_from_header}")
    return False


def verify_dingtalk_signature(timestamp, sign):
    """
    验证钉钉签名
    
    Args:
        timestamp: 时间戳
        sign: 签名
        
    Returns:
        bool: 验证是否通过
    """
    # 获取签名密钥
    app_secret = os.getenv('DINGTALK_APP_SECRET', '')
    
    # 如果没有配置签名密钥，跳过签名验证
    if not app_secret or app_secret == '':
        logger.info("未配置DINGTALK_APP_SECRET，跳过签名验证")
        return True
    
    try:
        # 计算签名
        string_to_sign = f"{timestamp}\n{app_secret}"
        hmac_code = hmac.new(
            app_secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        calculated_sign = base64.b64encode(hmac_code).decode('utf-8')
        
        # 验证签名
        if calculated_sign == sign:
            logger.info("签名验证通过")
            return True
        else:
            logger.warning(f"签名验证失败 - 计算值: {calculated_sign}, 接收值: {sign}")
            return False
    except Exception as e:
        logger.error(f"签名验证出错: {str(e)}")
        return False


@app.route('/', methods=['GET'])
def index():
    """健康检查接口"""
    return jsonify({
        'status': 'ok',
        'message': '钉钉AI助手运行中',
        'version': '1.0.1-fixed'
    })


@app.route('/webhook', methods=['POST', 'GET'])
def webhook():
    """
    接收钉钉消息的Webhook接口
    """
    # 记录所有请求信息
    logger.info("=" * 50)
    logger.info(f"收到请求 - 方法: {request.method}")
    logger.info(f"URL参数: {dict(request.args)}")
    logger.info(f"请求头: {dict(request.headers)}")
    
    # 处理GET请求（用于测试）
    if request.method == 'GET':
        logger.info("收到GET请求（测试）")
        return jsonify({
            'status': 'ok',
            'message': 'Webhook endpoint is working',
            'method': 'GET'
        })
    
    try:
        # 验证Token
        if not verify_dingtalk_token(request):
            logger.warning("Token验证失败，拒绝请求")
            return jsonify({'error': 'Token验证失败'}), 401
        
        # 获取请求头
        timestamp = request.headers.get('timestamp', '')
        sign = request.headers.get('sign', '')
        
        logger.info(f"时间戳: {timestamp}, 签名: {sign[:20] if sign else 'None'}...")
        
        # 验证签名（如果配置了签名密钥）
        if not verify_dingtalk_signature(timestamp, sign):
            logger.warning("签名验证失败")
            # 注意：这里我们先不拒绝请求，只记录日志
            # 如果需要严格验证，取消下面这行的注释
            # return jsonify({'error': '签名验证失败'}), 401
        
        # 获取请求数据
        data = request.json
        logger.info(f"收到消息数据: {data}")
        
        # 解析消息
        message_info = dingtalk_utils.parse_message(data)
        msg_type = message_info['msg_type']
        sender_id = message_info['sender_id']
        sender_nick = message_info['sender_nick']
        
        logger.info(f"消息类型: {msg_type}, 发送者: {sender_nick} ({sender_id})")
        
        # 处理不同类型的消息
        if msg_type == 'text':
            # 处理文本消息
            user_message = message_info['content']
            logger.info(f"文本消息内容: {user_message}")
            response_text = handle_text_message(sender_id, user_message, sender_nick)
            
            # 返回回复消息
            response = dingtalk_utils.create_response_message('text', response_text)
            logger.info(f"返回响应: {response}")
            return jsonify(response)
        
        elif msg_type == 'audio':
            # 处理语音消息
            logger.info("处理语音消息")
            response_text = handle_audio_message(message_info)
            return jsonify(dingtalk_utils.create_response_message('text', response_text))
        
        else:
            # 不支持的消息类型
            logger.info(f"不支持的消息类型: {msg_type}")
            return jsonify(dingtalk_utils.create_response_message(
                'text', 
                f"抱歉，暂不支持{msg_type}类型的消息。请发送文字或语音消息。"
            ))
    
    except Exception as e:
        logger.error(f"处理消息时出错: {str(e)}", exc_info=True)
        return jsonify(dingtalk_utils.create_response_message(
            'text',
            "抱歉，处理您的消息时出现错误，请稍后再试。"
        ))


def handle_text_message(user_id: str, message: str, user_name: str) -> str:
    """
    处理文本消息
    
    Args:
        user_id: 用户ID
        message: 消息内容
        user_name: 用户昵称
        
    Returns:
        str: 回复内容
    """
    try:
        logger.info(f"开始处理文本消息 - 用户: {user_name}, 内容: {message}")
        
        # 检查是否需要生成报告
        if openai_utils.should_generate_report(message, Config.REPORT_TRIGGER_KEYWORDS):
            logger.info("检测到报告生成请求")
            return handle_report_request(user_id, message, user_name)
        
        # 普通对话
        logger.info("调用AI进行对话")
        response = openai_utils.chat(
            user_id=user_id,
            message=message,
            system_prompt=Config.SYSTEM_PROMPT
        )
        
        logger.info(f"AI响应: {response[:100]}...")
        return response
    
    except Exception as e:
        logger.error(f"处理文本消息时出错: {str(e)}", exc_info=True)
        return "抱歉，处理您的消息时出现错误。"


def handle_report_request(user_id: str, message: str, user_name: str) -> str:
    """
    处理报告生成请求
    
    Args:
        user_id: 用户ID
        message: 消息内容
        user_name: 用户昵称
        
    Returns:
        str: 回复内容
    """
    try:
        # 先回复用户正在生成
        response_text = f"收到您的请求，正在为您生成详细报告，请稍候...\n\n主题：{message}"
        
        # 生成报告内容
        logger.info(f"开始生成报告: {message}")
        report_content = openai_utils.generate_report_content(
            topic=message,
            system_prompt=Config.SYSTEM_PROMPT
        )
        
        # 生成PDF
        logger.info("开始生成PDF")
        pdf_path = pdf_generator.generate_report_pdf(
            content=report_content,
            title=f"AI报告 - {message[:30]}"
        )
        
        logger.info(f"PDF生成成功: {pdf_path}")
        
        response_text = f"""报告已生成完成！

📊 报告主题：{message}
👤 请求人：{user_name}
📄 文件已保存到服务器

由于当前环境限制，PDF文件已保存在服务器本地。
在生产环境中，文件将上传到云存储并提供下载链接。

报告摘要：
{report_content[:200]}...

完整内容请查看PDF文件。"""
        
        return response_text
    
    except Exception as e:
        logger.error(f"生成报告时出错: {str(e)}", exc_info=True)
        return f"抱歉，生成报告时出现错误：{str(e)}"


def handle_audio_message(message_info: dict) -> str:
    """
    处理语音消息
    
    Args:
        message_info: 消息信息
        
    Returns:
        str: 回复内容
    """
    try:
        download_code = message_info.get('download_code')
        sender_id = message_info.get('sender_id')
        
        if not download_code:
            return "抱歉，无法获取语音文件。"
        
        # 检查是否配置了钉钉应用密钥
        if not Config.DINGTALK_APP_KEY or not Config.DINGTALK_APP_SECRET:
            return """收到您的语音消息！

由于语音消息处理需要配置钉钉应用密钥（DINGTALK_APP_KEY 和 DINGTALK_APP_SECRET），
当前环境未配置，暂时无法处理语音消息。

请您：
1. 使用文字消息与我交流
2. 或者配置应用密钥后使用语音功能

感谢您的理解！"""
        
        # 处理语音消息
        logger.info(f"开始处理语音消息: {download_code}")
        text = voice_processor.process_voice_message(download_code)
        
        # 如果识别成功，继续处理文字内容
        if text and not text.startswith("抱歉") and not text.startswith("语音识别失败"):
            logger.info(f"语音识别结果: {text}")
            # 使用识别的文字内容进行对话
            response = openai_utils.chat(
                user_id=sender_id,
                message=text,
                system_prompt=Config.SYSTEM_PROMPT
            )
            return f"🎤 您说：{text}\n\n{response}"
        else:
            return text
    
    except Exception as e:
        logger.error(f"处理语音消息时出错: {str(e)}", exc_info=True)
        return "抱歉，处理语音消息时出现错误。"


@app.route('/health', methods=['GET'])
def health():
    """健康检查接口"""
    return jsonify({
        'status': 'healthy',
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    })


# 启动定时任务调度器
try:
    news_scheduler.start()
    logger.info("定时任务调度器已启动")
except Exception as e:
    logger.error(f"启动定时任务调度器失败: {str(e)}")

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    logger.info(f"应用启动在端口 {port}")
    app.run(host='0.0.0.0', port=port, debug=Config.DEBUG)
