# 뉴스 요약 챗봇

키워드를 입력하면 Google 뉴스에서 관련 뉴스 10건을 찾아 요약해 주는 챗봇입니다.

## 기능

- 키워드로 Google 뉴스 검색 (최대 10건)
- 제목, 출처, 요약, 기사 링크 제공
- 웹 채팅 형태 UI

## 실행 방법

1. 가상환경 생성 및 활성화 (선택)

   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

2. 의존성 설치

   ```bash
   pip install -r requirements.txt
   ```

3. **(권장) API 키를 환경변수로 설정**  
   AI 요약·대화 기능을 쓰려면 Gemini API 키가 필요합니다. **키를 브라우저에 노출하지 않으려면** 서버 실행 전에 환경변수로 넣으세요.

   ```bash
   set GEMINI_API_KEY=여기에_API_키
   uvicorn app.main:app --reload
   ```

   (PowerShell: `$env:GEMINI_API_KEY="여기에_API_키"`)

4. 서버 실행 (프로젝트 루트 `chatbot` 폴더에서)

   ```bash
   uvicorn app.main:app --reload
   ```

5. 브라우저에서 접속

   - http://127.0.0.1:8000  
   - 환경변수 `GEMINI_API_KEY`가 설정되어 있으면 API 키 입력란은 숨겨지고, 서버에서만 키를 사용합니다.

## API

- `GET /api/news?keyword=검색어`  
  - 검색어에 해당하는 Google 뉴스 10건과 요약을 JSON으로 반환합니다.
- `GET /api/gemini/status`  
  - 환경변수 `GEMINI_API_KEY` 설정 여부를 반환합니다.
- `POST /api/gemini/generate`  
  - Gemini API 프록시 (API 키는 서버 환경변수만 사용, 브라우저로 키 전달 안 함).

## 기술 스택

- **백엔드**: FastAPI, httpx, feedparser (Google News RSS)
- **프론트엔드**: HTML, CSS, JavaScript
