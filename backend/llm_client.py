import os
import requests
from typing import Optional, Dict, Any
from dotenv import load_dotenv


load_dotenv()


class QianwenClient:
    def __init__(self, api_key: Optional[str] = None, 
                 base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"):
        self.api_key = api_key or os.getenv("QIANWEN_API_KEY")
        self.base_url = base_url
        self.model = os.getenv("LLM_MODEL", "qwen-turbo")
        
        if not self.api_key:
            print("Warning: QIANWEN_API_KEY not configured, LLM will be disabled")
    
    def is_configured(self) -> bool:
        return self.api_key is not None and len(self.api_key) > 0
    
    def generate(self, prompt: str, 
                temperature: float = 0.7,
                max_tokens: int = 500,
                top_p: float = 0.9) -> str:
        if not self.is_configured():
            return "LLM not configured"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "input": {
                "prompt": prompt
            },
            "parameters": {
                "temperature": temperature,
                "max_tokens": max_tokens,
                "top_p": top_p
            }
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            return result.get("output", {}).get("text", "No response")
        except Exception as e:
            print(f"Qianwen API error: {e}")
            return f"Error: {str(e)}"
