
import uvicorn
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

if __name__ == "__main__":
    print("="*60)
    print("  外卖配送路径规划系统 - 后端服务")
    print("="*60)
    print("\n启动服务中...")
    print("服务地址: http://localhost:8000")
    print("API文档: http://localhost:8000/docs")
    print("\n按 Ctrl+C 停止服务\n")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

