"""
키워드로 Google 뉴스 10개 검색 및 요약 API
Gemini API 키는 환경변수 GEMINI_API_KEY 로 설정 (서버에서만 사용, 브라우저에 노출 안 함)
"""
import os
import re
from urllib.parse import quote_plus

import feedparser
import httpx
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI(title="뉴스 요약 챗봇", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 (프론트엔드)
app.mount("/static", StaticFiles(directory="static"), name="static")


def strip_html(html: str) -> str:
    """HTML 태그 제거"""
    if not html:
        return ""
    return re.sub(r"<[^>]+>", "", html).strip()


def build_news_rss_url(keyword: str, lang: str = "ko", country: str = "KR") -> str:
    """Google News 검색 RSS URL 생성"""
    encoded = quote_plus(keyword)
    ceid = f"{country}:{lang}"
    return f"https://news.google.com/rss/search?q={encoded}&hl={lang}&gl={country}&ceid={ceid}"


def fetch_google_news(keyword: str, max_items: int = 10) -> list[dict]:
    """Google News RSS에서 키워드로 뉴스 최대 max_items개 조회"""
    url = build_news_rss_url(keyword)
    try:
        # User-Agent가 없으면 차단될 수 있음
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
        feed = feedparser.parse(resp.content)
    except Exception as e:
        raise RuntimeError(f"뉴스 조회 실패: {e}") from e

    items = []
    for entry in feed.entries[:max_items]:
        title = getattr(entry, "title", "") or ""
        link = getattr(entry, "link", "") or ""
        published = getattr(entry, "published", "") or ""
        source = ""
        if hasattr(entry, "source") and entry.source:
            source = getattr(entry.source, "title", "") or ""
        summary = strip_html(getattr(entry, "summary", "") or "")
        items.append({
            "title": title,
            "link": link,
            "published": published,
            "source": source,
            "summary": summary[:300] + "..." if len(summary) > 300 else summary,
        })
    return items


def build_summary(news_list: list[dict], keyword: str) -> str:
    """뉴스 목록을 요약한 텍스트 생성"""
    if not news_list:
        return f"'{keyword}'에 대한 뉴스가 없습니다."
    lines = [f"**'{keyword}' 관련 뉴스 {len(news_list)}건 요약**\n"]
    for i, n in enumerate(news_list, 1):
        lines.append(f"{i}. {n['title']}")
        if n.get("source"):
            lines.append(f"   출처: {n['source']}")
        if n.get("summary"):
            lines.append(f"   요약: {n['summary']}")
        lines.append("")
    return "\n".join(lines).strip()


class NewsResponse(BaseModel):
    keyword: str
    total: int
    summary: str
    items: list[dict]


@app.get("/api/news", response_model=NewsResponse)
def get_news(keyword: str = Query(..., min_length=1, description="검색 키워드")):
    """키워드로 Google 뉴스 10개 조회 후 요약 반환"""
    news_list = fetch_google_news(keyword, max_items=10)
    summary = build_summary(news_list, keyword)
    return NewsResponse(
        keyword=keyword,
        total=len(news_list),
        summary=summary,
        items=news_list,
    )


GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL_DEFAULT = "gemini-2.5-flash"


@app.get("/api/gemini/status")
def gemini_status():
    """환경변수 GEMINI_API_KEY 가 설정되어 있으면 서버에서 API 키 사용 가능"""
    if not GEMINI_API_KEY:
        return {"available": False}
    return {"available": True, "model": GEMINI_MODEL_DEFAULT}


class GeminiGenerateRequest(BaseModel):
    model: str | None = None
    systemInstruction: dict | None = None
    contents: list
    generationConfig: dict | None = None


@app.post("/api/gemini/generate")
def gemini_generate(req: GeminiGenerateRequest):
    """Gemini API 프록시 (API 키는 서버 환경변수만 사용)"""
    from fastapi import HTTPException
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY 환경변수가 설정되지 않았습니다.")
    model = req.model or GEMINI_MODEL_DEFAULT
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
    body = {"contents": req.contents}
    if req.systemInstruction:
        body["systemInstruction"] = req.systemInstruction
    if req.generationConfig:
        body["generationConfig"] = req.generationConfig
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(url, json=body)
        if not resp.is_success:
            raise HTTPException(status_code=resp.status_code, detail=resp.text or "Gemini API 오류")
        return resp.json()


@app.get("/")
def index():
    """챗봇 페이지"""
    return FileResponse("뉴스챗봇.html")
