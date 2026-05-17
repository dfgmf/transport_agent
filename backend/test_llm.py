from dotenv import load_dotenv
load_dotenv()
import os
import requests
import json

api_key = os.getenv('QIANWEN_API_KEY', '')
model_name = os.getenv('LLM_MODEL', 'qwen-turbo')
base_url = 'https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation'

headers = {
    'Authorization': f'Bearer {api_key}',
    'Content-Type': 'application/json'
}

payload = {
    'model': model_name,
    'input': {
        'prompt': '返回JSON格式 {"status": "ok", "message": "test"}'
    },
    'parameters': {
        'temperature': 0.7,
        'max_tokens': 500
    }
}

try:
    response = requests.post(base_url, headers=headers, json=payload, timeout=30)
    print('Status:', response.status_code)
    print('Response:', response.text[:500])
except Exception as e:
    print('Error:', str(e))