from typing import Literal
from urllib.parse import urlsplit
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from app.config import settings
from app.service.sync_jobs import get_jobs, start_job
from app.utils.api_utils import ok

router = APIRouter(tags=["sync"])

def local_access(request: Request):
    # Local tooling only. Do not trust forwarded headers or allow arbitrary
    # origins to trigger a database write through the browser.
    if settings.ENVIRONMENT != "development" or not request.client or request.client.host not in {"127.0.0.1", "::1"}:
        raise HTTPException(403, "网页同步仅支持本机开发环境")
    origin = request.headers.get("origin")
    if origin and (origin not in settings.cors_origin_list or urlsplit(origin).hostname not in {"localhost", "127.0.0.1", "::1"}):
        raise HTTPException(403, "同步请求来源不允许")
    if not origin and request.method == "POST":
        raise HTTPException(403, "同步请求需要本机网页来源")

class SyncRequest(BaseModel):
    mode: Literal["daily", "full"]

@router.get("/sync/jobs", dependencies=[Depends(local_access)])
def jobs():
    return ok(get_jobs())

@router.post("/sync/jobs", dependencies=[Depends(local_access)])
def launch(body: SyncRequest):
    try:
        return ok(start_job(body.mode))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
