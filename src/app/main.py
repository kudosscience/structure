from fastapi import FastAPI

from app.api.routes import agent, invoices, review, tenants
from app.config import settings

app = FastAPI(title=settings.app_name, version="0.1.0")

app.include_router(tenants.router)
app.include_router(agent.router)
app.include_router(review.router)
app.include_router(invoices.router)


@app.get("/health")
def health():
    return {"status": "ok"}
