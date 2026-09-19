"""Small search payloads and repository report access."""
import re
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, or_
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import StockBasic
from app.utils.api_utils import ok

router = APIRouter(tags=["research"])
REPORT_ROOT = Path(__file__).resolve().parents[3] / "outputs" / "reports"

@router.get("/stocks/search")
def search_stocks(q: str = Query(..., min_length=1, max_length=60), limit: int = Query(12, ge=1, le=30), db: Session = Depends(get_db)):
    term = q.strip()
    if not term:
        return ok([])
    pattern = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    rows = db.query(StockBasic.ts_code, StockBasic.name, StockBasic.industry).filter(
        or_(StockBasic.name.ilike(pattern, escape="\\"), StockBasic.ts_code.ilike(pattern, escape="\\"), StockBasic.cnspell.ilike(pattern, escape="\\")),
        StockBasic.list_status == "L",
    ).order_by(case((StockBasic.ts_code == term.upper(), 0), (StockBasic.symbol == term, 0), (StockBasic.name == term, 0), else_=1), StockBasic.ts_code).limit(limit).all()
    return ok([{"tsCode": r.ts_code, "name": r.name, "industry": r.industry} for r in rows])

def report_files(ts_code):
    symbol = ts_code.split(".")[0]
    if not re.fullmatch(r"\d{6}(?:\.(?:SH|SZ|BJ))?", ts_code):
        raise HTTPException(422, "无效股票代码")
    if not REPORT_ROOT.exists():
        return []
    supported_suffixes = {".md", ".markdown", ".html", ".htm"}
    files = (
        p
        for folder in REPORT_ROOT.glob(f"{symbol}_*")
        if folder.is_dir()
        for p in folder.iterdir()
        if p.is_file()
        and p.suffix.lower() in supported_suffixes
        and p.resolve().is_relative_to(REPORT_ROOT.resolve())
    )
    return sorted(
        files,
        key=lambda p: (
            (match.group(1) if (match := re.search(r"_(\d{10})(?:_[^.]*)?\.(?:md|markdown|html?)$", p.name, re.IGNORECASE)) else ""),
            p.name,
        ),
        reverse=True,
    )

@router.get("/reports/{ts_code}")
def list_reports(ts_code: str):
    return ok([{"name": p.name, "path": p.relative_to(REPORT_ROOT).as_posix(), "updatedAt": p.stat().st_mtime} for p in report_files(ts_code)])

@router.get("/reports/{ts_code}/content")
def read_report(ts_code: str, name: str = Query(..., max_length=200)):
    for p in report_files(ts_code):
        if p.name == name:
            return ok({"name": name, "format": "html" if p.suffix.lower() in {".html", ".htm"} else "markdown", "content": p.read_text(encoding="utf-8")})
    raise HTTPException(404, "报告不存在")
