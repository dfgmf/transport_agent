from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import orders

app = FastAPI(title="外卖配送路径规划系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(orders.router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "外卖配送路径规划系统 - 合规路径优化"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}