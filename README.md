# AI 게시판 도우미

정글 학습 게시판 데이터를 바탕으로 RAG, MCP, Agent를 직접 구현해 보는 학습 프로젝트입니다.
게시판 자체는 최소 기능만 갖추고, 그 위에 AI 도우미 기능을 단계적으로 붙입니다.

| Day | 목표 | 상태 |
|---|---|---|
| Day 1 | 게시판 웹앱 기본 구현 (목록, 상세, 작성, 댓글) | 완료 |
| Day 2 | LLM API 연결과 RAG 준비 | |
| Day 3 | RAG 질의응답 구현 | |
| Day 4 | MCP tool 구현 | |
| Day 5 | Agent와 통합 시나리오 구현 | |

## 사용 기술

| 구분 | 기술 |
|---|---|
| Frontend | HTML, CSS, JavaScript (fetch) |
| Backend | Flask |
| Database | MongoDB (pymongo) |
| 환경 변수 | python-dotenv |

## 실행 방법

### 1. 준비

```bash
brew services start mongodb-community   # MongoDB 실행
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. 환경 변수 (`.env`)

```
MONGO_URI=mongodb://localhost:27017
DB_NAME=ai_board
```

### 3. 데이터 넣기와 서버 실행

```bash
python seed.py                              # 게시글 30개로 초기화
flask --app app run --debug --port 5001
```

브라우저에서 http://localhost:5001/ 에 접속합니다.

> macOS는 5000번 포트를 AirPlay 수신기가 사용하므로 5001번을 씁니다.

## 폴더 구조

```
├── app.py            # Flask 앱: API 라우트, 입력 검증, 정적 파일 서빙
├── db.py             # MongoDB 연결과 게시글 조회/저장 함수
├── seed.py           # seed_data.json을 읽어 posts를 초기화
├── seed_data.json    # seed 게시글 30개
└── static/
    ├── index.html    # 목록
    ├── post.html     # 상세 (post.html?id=...)
    ├── write.html    # 작성
    ├── style.css
    └── js/
        ├── api.js    # fetch 공통 함수 (apiGet, apiPost), formatDate
        ├── list.js
        ├── post.js
        └── write.js
```

- Flask는 JSON API만 담당하고, 화면은 정적 HTML에서 JS가 `fetch`로 API를 호출해 채웁니다.
- 조회와 저장 함수를 `db.py`에 모아 두어, 이후 MCP tool에서 Flask 없이 같은 함수를 재사용할 수 있게 했습니다.

## 웹 화면

| 화면 | 파일 | 기능 |
|---|---|---|
| 목록 | `index.html` | 제목, 작성자, 태그, 작성일, 댓글 수 (최신순) |
| 상세 | `post.html?id=...` | 본문, 댓글 목록, 새로고침 없는 댓글 작성, AI 요약 버튼(준비 중) |
| 작성 | `write.html` | 제목, 본문, 작성자, 태그(쉼표 구분) 입력, 저장 후 상세로 이동, AI로 점검 버튼(준비 중) |
| AI 도우미 | | Day 3 예정 |

## API 목록

| Method | Path | 설명 | 성공 | 오류 |
|---|---|---|---|---|
| GET | `/api/posts` | 목록 (본문, 댓글 제외, `comment_count` 포함) | 200 | |
| GET | `/api/posts/<id>` | 상세 (본문, 댓글 포함) | 200 | 400 잘못된 id, 404 없는 글 |
| POST | `/api/posts` | 글 작성 | 201 | 400 필수값 누락 |
| POST | `/api/posts/<id>/comments` | 댓글 작성 | 201 | 400 필수값 누락/잘못된 id, 404 없는 글 |
| POST | `/api/rag/ask` | 게시판 데이터 기반 질문 답변 | | Day 3 예정 |
| POST | `/api/agent/run` | 자연어 요청으로 Agent 실행 | | Day 5 예정 |

오류 응답 형식은 모든 API가 같습니다.

```json
{ "error": "title is required" }
```

| 상황 | 상태 코드 | 메시지 예 |
|---|---|---|
| 필수값 누락, 공백만 있는 값 | 400 | `title is required` |
| id가 ObjectId 형식이 아님 | 400 | `invalid post id` |
| id 형식은 맞지만 글이 없음 | 404 | `post not found` |

### 요청 예시

```bash
curl -X POST http://localhost:5001/api/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"제목","body":"본문","author":"me","tags":["운영체제","스레드"]}'

curl -X POST http://localhost:5001/api/posts/<id>/comments \
  -H "Content-Type: application/json" \
  -d '{"author":"me","body":"댓글입니다"}'
```

## 데이터 구조

`ai_board` DB의 `posts` 컬렉션 하나를 씁니다. 댓글과 태그는 게시글 문서 안에 넣었습니다.

```json
{
  "_id": "ObjectId",
  "title": "프로세스와 스레드는 정확히 뭐가 다른가요?",
  "body": "...",
  "author": "student01",
  "tags": ["운영체제", "프로세스", "스레드"],
  "comments": [
    { "author": "student02", "body": "...", "created_at": "2026-12-08T10:00:00" }
  ],
  "created_at": "2026-12-08T09:30:00"
}
```

- 응답할 때 `_id`(ObjectId)는 문자열 `id`로 바꿉니다.
- 날짜는 ISO 형식 문자열입니다. 문자열이어도 정렬과 기간 비교가 올바르게 됩니다.
- 태그는 저장할 때 앞뒤 공백을 제거하고 빈 값은 버립니다.
- `created_at`은 클라이언트가 아니라 서버가 채웁니다.

### seed 데이터

`seed_data.json`에 게시글 30개가 있고, 이후 단계의 시연을 위한 데이터를 일부러 넣어 두었습니다.

| 분류 | 개수 | 시연용으로 넣은 것 | 쓰이는 곳 |
|---|---|---|---|
| 운영체제/네트워크 | 8 | 프로세스/스레드/문맥 교환 글 3개 | 통합 시나리오 (중복 글 확인) |
| 알고리즘 스터디 | 7 | 질문과 풀이 공유 | RAG 질의응답 |
| RAG/LLM 학습 Q&A | 7 | chunk, embedding 관련 글 | RAG 질의응답 |
| 프로젝트 회고 | 5 | 1,000자 이상 긴 본문 4개 | chunk 분할 확인 |
| 기타 | 3 | 댓글로 의견이 갈리는 글 | Agent 운영자 보조 |

- 날짜를 JSON에 고정하지 않고 `days_ago`(며칠 전)로 적어 두었습니다. `seed.py`가 실행 시점 기준으로 날짜를 계산하므로, 언제 실행해도 절반(15개)은 최근 일주일 안의 글입니다 (Agent 주간 리포트용).
- `seed.py`는 기존 데이터를 지우고 다시 넣기 때문에 여러 번 실행해도 결과가 같습니다.

## 테스트

### Day 1: API 상태 코드

| 요청 | 기대 | 결과 |
|---|---|---|
| `GET /api/posts` | 200 | 200 |
| `GET /api/posts/<id>` | 200 | 200 |
| `GET /api/posts/abc` | 400 | 400 |
| `GET /api/posts/000000000000000000000000` | 404 | 404 |
| `POST /api/posts` (정상) | 201 | 201 |
| `POST /api/posts` (제목 공백) | 400 | 400 |
| `POST /api/posts/<id>/comments` (정상) | 201 | 201 |
| `POST /api/posts/<id>/comments` (본문 누락) | 400 | 400 |
| `POST /api/posts/abc/comments` | 400 | 400 |
| `POST /api/posts/000000000000000000000000/comments` | 404 | 404 |

## 구현하며 배운 점

> 초안입니다. 본인 말로 다듬어 주세요.

- **`fetch`는 400, 404에서 예외를 던지지 않는다.** 네트워크 오류일 때만 예외가 나기 때문에 `res.ok`를 직접 확인해야 한다. 그래서 `api.js`에서 오류 응답이면 서버의 `error` 메시지로 예외를 던지도록 감쌌고, 화면 코드는 `try/catch` 하나로 오류를 표시할 수 있게 됐다.
- **사용자 입력은 `innerHTML`이 아니라 `textContent`로 넣어야 한다.** 제목에 `<img onerror=...>`를 넣어 보니 `textContent`로는 글자 그대로 보였다. 누구나 글을 쓰는 게시판이라 XSS를 막는 기본이다.
- **`<form>` 안의 `<button>`은 기본이 `submit`이다.** "AI로 점검" 버튼에 `type="button"`을 달지 않으면 점검을 누를 때 글이 저장된다.
- **MongoDB의 `ObjectId`는 JSON으로 바로 바뀌지 않는다.** 응답 전에 `_id`를 문자열 `id`로 바꾸는 `to_json` 함수를 만들었다.
- **`MongoClient`는 만들 때가 아니라 첫 쿼리를 보낼 때 접속한다.** MongoDB는 `brew services`로 백그라운드 서비스로 돌고 있어서, 터미널에서 켜지 않아도 연결됐다.
- **"형식이 틀린 id"(400)와 "없는 글"(404)을 구분했다.** `db.py`가 각각 `ValueError`와 `None`으로 알려 주고 `app.py`가 상태 코드로 바꾼다. 데이터 처리와 HTTP 처리를 나누니 Day 4 MCP tool에서도 같은 함수를 쓸 수 있다.
- **`.gitignore`는 브랜치마다 따로 있다.** `main`에 `.gitignore`가 없어서 브랜치를 바꿀 때 `.env`가 변경사항으로 잡혔고, GitHub Desktop이 그걸 stash에 넣어 `.env`가 사라진 것처럼 보였다.
- **브라우저는 JS 파일을 캐시한다.** 파일을 만들기 전에 열어 둔 탭에서는 `apiGet is not defined`가 났고, 강력 새로고침(`Cmd + Shift + R`)으로 해결됐다.

## 한계점과 개선 아이디어

- 회원가입, 로그인이 없어서 작성자를 아무 문자열로나 입력할 수 있습니다.
- 글 수정, 삭제, 페이지네이션, 검색 화면이 없습니다.
- 목록 API가 전체 게시글을 한 번에 보냅니다. 글이 많아지면 페이지네이션이 필요합니다.
- 댓글을 게시글 문서 안에 넣었기 때문에, 댓글이 아주 많아지면 MongoDB 문서 크기 제한(16MB)에 가까워질 수 있습니다. 그때는 `comments` 컬렉션으로 분리해야 합니다.
- 제목, 본문 길이 제한이 없습니다.
- 날짜에 시간대 정보가 없습니다 (서버의 로컬 시각 기준).
