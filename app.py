from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router
from storage.database import init_db
from config.settings import settings
from utils.logger import logger
import os

# 创建日志目录
os.makedirs("logs", exist_ok=True)

# 初始化FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered PR code review system with multi-agent architecture",
    version="0.1.0",
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含路由
app.include_router(router, tags=["review"])

# 根路径路由
@app.get("/")
async def root():
    """根路径 - API 文档和界面链接"""
    return {
        "message": "🛡️ Code-Guardian API Server",
        "version": "0.1.0",
        "endpoints": {
            "api_docs": "/docs",
            "review_api": "/review",
            "webhook": "/webhook/github",
            "health": "/health"
        },
        "web_ui": "运行 'streamlit run streamlit_ui.py' 启动 Web 界面"
    }


# 事件处理
@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info(f"Starting {settings.APP_NAME}...")
    init_db()
    logger.info("Database initialized")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info(f"Shutting down {settings.APP_NAME}...")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
    )
