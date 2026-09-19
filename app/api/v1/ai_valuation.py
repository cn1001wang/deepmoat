from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.service.ai import AnalysisMode, generate_valuation, save_valuation_report
from app.service.ai.client import AIResponseError

router = APIRouter(prefix="/ai", tags=["ai"])


class ValuationRequest(BaseModel):
    ts_code: str
    # 评分模式（投资体系 v2 第九章）：None/auto 由 AI 按 9.1 决策树自判
    mode: Optional[AnalysisMode] = None
    # 页面传入的临时凭据仅用于本次请求，不在服务端持久化。
    api_url: Optional[str] = None
    api_key: Optional[str] = None
    model: Optional[str] = None


class ValuationSaveRequest(BaseModel):
    ts_code: str
    content: str


@router.post("/valuation")
async def ai_valuation(req: ValuationRequest, db: Session = Depends(get_db)):
    try:
        result = await generate_valuation(
            req.ts_code,
            db,
            req.mode,
            api_url=req.api_url,
            api_key=req.api_key,
            model=req.model,
        )
    except AIResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"code": 200, "data": result, "message": "ok"}


@router.post("/valuation/save")
def ai_valuation_save(req: ValuationSaveRequest, db: Session = Depends(get_db)):
    path = save_valuation_report(req.ts_code, req.content, db)
    return {"code": 200, "data": {"path": path}, "message": "ok"}
