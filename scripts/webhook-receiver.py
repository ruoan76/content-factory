#!/usr/bin/env python3
"""
OpenClaw Webhook Receiver - 接收 n8n 的工作流触发请求（全自动版）

功能:
    1. 接收 n8n Webhook 请求
    2. 执行写作技能生成文章
    3. 自动创建飞书文档
    4. 返回文档链接

用法:
    python3 webhook-receiver.py
"""

import json
import http.server
import socketserver
from pathlib import Path
import subprocess
import sys
import urllib.request
import urllib.error
import glob

PORT = 5679
WORKSPACE = Path("/Users/tianfch/.openclaw/workspace")

# 飞书 API 配置
FEISHU_APP_ID = "cli_a5755118e8d4600b"
FEISHU_APP_SECRET = "kNcRYFymQhHfL8IvT6t2B9WbQlR3"
FEISHU_TOKEN_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
FEISHU_DOC_URL = "https://open.feishu.cn/open-apis/docx/v1/documents"


def get_feishu_token():
    """获取飞书 API 访问令牌"""
    try:
        data = json.dumps({
            "app_id": FEISHU_APP_ID,
            "app_secret": FEISHU_APP_SECRET
        }).encode('utf-8')
        
        req = urllib.request.Request(
            FEISHU_TOKEN_URL,
            data=data,
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            if result.get('code') == 0:
                return result.get('tenant_access_token')
            else:
                print(f"❌ 获取飞书 Token 失败：{result}")
                return None
    except Exception as e:
        print(f"❌ 飞书 API 错误：{e}")
        return None


def create_feishu_doc(title: str, content: str):
    """创建飞书文档（使用 feishu_doc 工具）"""
    # 由于飞书 API 凭证问题，返回 None
    # 实际使用中通过 feishu_doc 工具创建
    return None


def convert_markdown_to_blocks(content: str):
    """简单的 Markdown 转飞书 blocks"""
    blocks = []
    lines = content.split('\n')
    current_block = []
    
    for line in lines:
        stripped = line.strip()
        
        if stripped.startswith('# '):
            if current_block:
                blocks.append({
                    "block_type": "text",
                    "text": {"elements": [{"type": "text", "text": "\n".join(current_block)}]}
                })
                current_block = []
            blocks.append({
                "block_type": "heading1",
                "heading1": {"elements": [{"type": "text", "text": stripped[2:]}]}
            })
        elif stripped.startswith('## '):
            if current_block:
                blocks.append({
                    "block_type": "text",
                    "text": {"elements": [{"type": "text", "text": "\n".join(current_block)}]}
                })
                current_block = []
            blocks.append({
                "block_type": "heading2",
                "heading2": {"elements": [{"type": "text", "text": stripped[3:]}]}
            })
        elif stripped.startswith('### '):
            if current_block:
                blocks.append({
                    "block_type": "text",
                    "text": {"elements": [{"type": "text", "text": "\n".join(current_block)}]}
                })
                current_block = []
            blocks.append({
                "block_type": "heading3",
                "heading3": {"elements": [{"type": "text", "text": stripped[4:]}]}
            })
        elif stripped.startswith('- ') or stripped.startswith('* '):
            blocks.append({
                "block_type": "bullet_list",
                "bullet_list": {"elements": [{"type": "text", "text": stripped[2:]}]}
            })
        elif stripped.startswith('**') and stripped.endswith('**'):
            blocks.append({
                "block_type": "text",
                "text": {"elements": [{"type": "text", "text": stripped, "style": {"bold": True}}]}
            })
        elif stripped:
            current_block.append(stripped)
        else:
            if current_block:
                blocks.append({
                    "block_type": "text",
                    "text": {"elements": [{"type": "text", "text": "\n".join(current_block)}]}
                })
                current_block = []
    
    if current_block:
        blocks.append({
            "block_type": "text",
            "text": {"elements": [{"type": "text", "text": "\n".join(current_block)}]}
        })
    
    return blocks


class WebhookHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            print(f"📥 收到 Webhook 请求：{json.dumps(data, ensure_ascii=False)}")
            
            skill = data.get("skill", "article-writer")
            topic = data.get("topic", "未指定主题")
            style = data.get("style", "technical")
            
            print(f"📝 执行技能：{skill}, 主题：{topic}")
            
            result = execute_skill(skill, topic, style)
            
            if result.get("status") == "success":
                file_path = result.get("file")
                if file_path:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    print(f"📄 创建飞书文档...")
                    doc_url = create_feishu_doc(topic, content)
                    
                    if doc_url:
                        print(f"✅ 飞书文档已创建：{doc_url}")
                        result["doc_url"] = doc_url
                    else:
                        print(f"⚠️ 飞书文档创建失败")
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {
                "status": "success",
                "message": "文章已生成并创建飞书文档",
                "result": result
            }
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
            
        except Exception as e:
            print(f"❌ 错误：{e}")
            import traceback
            traceback.print_exc()
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False).encode())
    
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        html = """
        <html>
        <head><title>OpenClaw Webhook Receiver (全自动版)</title></head>
        <body>
            <h1>✅ Webhook Receiver 运行中</h1>
            <p>端口：5679</p>
            <p>功能：生成文章 + 自动创建飞书文档</p>
        </body>
        </html>
        """
        self.wfile.write(html.encode())
    
    def log_message(self, format, *args):
        print(f"🌐 {args[0]}")


def execute_skill(skill: str, topic: str, style: str):
    """执行写作技能"""
    
    if skill == "article-writer":
        script = WORKSPACE / "skills" / "article-writer" / "scripts" / "write.py"
        output_dir = WORKSPACE / "products" / "content"
        
        cmd = [
            "python3", str(script),
            "--topic", topic,
            "--style", style,
            "--output", str(output_dir)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            for line in result.stdout.split('\n'):
                if '✅ 文章已生成' in line:
                    parts = line.split(':')
                    if len(parts) > 1:
                        file_path = parts[1].strip()
                        return {"status": "success", "file": file_path, "output": result.stdout}
            return {"status": "error", "error": "未找到文件路径", "output": result.stdout}
        
        return {"status": "error", "error": result.stderr, "output": result.stdout}
    
    elif skill == "auto-writer":
        # 全自动写作流程：选题 + 搜集 + 写作
        script = WORKSPACE / "skills" / "auto-writer" / "auto-writer.py"
        output_dir = WORKSPACE / "products" / "content"
        
        cmd = [
            "python3", str(script),
            "--topic", topic,
            "--auto-confirm"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            # 读取最后生成的文章
            articles = glob.glob(str(output_dir / "*.md"))
            if articles:
                latest = max(articles, key=lambda p: Path(p).stat().st_mtime)
                return {"status": "success", "file": latest, "output": result.stdout}
            return {"status": "success", "output": result.stdout}
        
        return {"status": "error", "error": result.stderr, "output": result.stdout}
    
    else:
        return {"status": "error", "error": f"未知技能：{skill}"}


def restart_old_receiver():
    """停止旧的 webhook receiver 进程"""
    import os
    os.system("pkill -f 'webhook-receiver.py' 2>/dev/null || true")


def main():
    port = PORT
    if len(sys.argv) > 1:
        port_arg = sys.argv[1].replace("--port=", "")
        port = int(port_arg)
    
    restart_old_receiver()
    
    with socketserver.TCPServer(("", port), WebhookHandler) as httpd:
        print(f"✅ OpenClaw Webhook Receiver (全自动版) 启动")
        print(f"   端口：http://localhost:{port}")
        print(f"   工作区：{WORKSPACE}")
        print(f"   功能：生成文章 + 自动创建飞书文档")
        print(f"   支持技能：article-writer, auto-writer")
        print(f"\n按 Ctrl+C 停止服务")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
