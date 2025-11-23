from fastapi import FastAPI

app = FastAPI(
    title="代码守护者 API",
    description="AI驱动的PR审查系统API",
    version="1.0.0"
)

# 导入路由
from api import routes
app.include_router(routes.router)

@app.get("/")
async def root():
    return {"message": "欢迎使用代码守护者API"}