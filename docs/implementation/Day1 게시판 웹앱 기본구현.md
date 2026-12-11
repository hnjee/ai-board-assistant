# Day 1. 게시판 웹앱 기본 구현

> **오늘의 목표**: 목록, 상세, 작성, 댓글 API와 화면이 브라우저에서 동작한다.
>
> 게시판은 **AI 기능을 붙이기 위한 바탕**일 뿐입니다. 예쁘게 만들거나 기능을 늘리는 데 시간을 쓰지 말고, 최소 기능만 빠르게 완성합니다.

---

## 1. 요구사항 (과제 가이드 기준)

### 1-1. 필수 화면

| 화면 | 필수 기능 | Day 1 범위 |
|---|---|---|
| 게시글 목록 | 제목, 작성자, 태그, 작성일 표시 | 구현 |
| 게시글 상세 | 본문, 댓글, **AI 요약 버튼** 표시 | 본문과 댓글 구현, AI 요약 버튼은 **자리만** |
| 게시글 작성 | 제목, 본문, 태그 입력 후 저장 | 구현, **"AI로 점검" 버튼은 자리만** |
| AI 도우미 | 질문 입력, 답변 출력, 참고 게시글 표시 | Day 3에 구현 |

### 1-2. 필수 API

| Method | Path | 역할 | Day 1 범위 |
|---|---|---|---|
| GET | `/api/posts` | 게시글 목록 조회 | 구현 |
| GET | `/api/posts/<id>` | 게시글 상세 조회 | 구현 |
| POST | `/api/posts` | 게시글 작성 | 구현 |
| POST | `/api/posts/<id>/comments` | 댓글 작성 | 구현 |
| POST | `/api/rag/ask` | 게시판 데이터 기반 질문 답변 | Day 3 |
| POST | `/api/agent/run` | 자연어 요청을 받아 Agent 실행 | Day 5 |

### 1-3. 데이터 요구사항

- 게시글 **30개 이상**을 DB에 저장 (seed data)
- 각 게시글에는 제목, 본문, 작성자, 태그, 댓글, 작성일이 포함되어야 함
- 주제 예시: 정글 학습 Q&A, 알고리즘 스터디, 운영체제/네트워크 질문, 프로젝트 회고

### 1-4. 범위 밖 (하지 않는 것)

- 회원가입, 로그인 → 작성자는 **임의의 문자열**로 입력
- 글 수정, 삭제, 페이지네이션, 검색 화면, 디자인 다듬기

---

## 2. 개발을 위해 정한 것

> 이 장에는 **Day 1에서 내린 결정과 그 이유**를 적습니다. 기술 스택, 환경 변수, 폴더 구조, 실행 방법의 **현재 전체 상태는 README**에서 관리하고, 여기서는 README에 반영할 것만 2-6에 정리합니다.

### 2-1. 선택한 기술과 이유

| 구분 | 선택 | 이유 |
|---|---|---|
| Frontend | HTML + CSS + JavaScript (바닐라) | 가이드 권장, 프레임워크 학습 불필요 |
| API 호출 | `fetch` | 브라우저 내장, 설치 불필요 |
| Backend | Flask | 가이드 권장 |
| Database | **로컬 MongoDB** + `pymongo` | 입학시험에서 사용해 익숙함, 가이드의 JSON 구조를 그대로 저장 가능 |
| 환경 변수 | `python-dotenv` + `.env` | DB 주소, (나중에) API 키 관리 |

### 2-2. 구조 원칙

- **Flask는 JSON API 서버 역할만** 합니다. HTML을 만들어 주지 않습니다 (`render_template` 사용 안 함).
- **화면은 정적 HTML 파일**이고, JS가 `fetch`로 API를 호출해 데이터를 채웁니다.
- 페이지는 **HTML 파일 여러 개**로 나눕니다. 라우터나 SPA는 쓰지 않습니다.
- **`db.py`와 `app.py`를 나눕니다.** 게시글을 조회하고 저장하는 함수를 `db.py`에 모아 두면, Day 4에서 MCP tool(`search_posts`, `get_post`)을 만들 때 Flask 없이 **같은 함수를 그대로 재사용**할 수 있습니다. `app.py`는 입력 검증과 HTTP 상태 코드만 담당합니다.

```
[브라우저]  index.html / post.html / write.html
     │  fetch("/api/posts")
     ▼
[Flask]     app.py  ──  JSON 반환
     │  pymongo
     ▼
[MongoDB]   ai_board DB → posts 컬렉션
```

### 2-3. 데이터 구조: `posts` 컬렉션

댓글과 태그를 **게시글 문서 안에** 넣습니다. 테이블을 나눌 필요가 없습니다.

```json
{
  "_id": ObjectId("6757a1b2c3d4e5f6a7b8c9d0"),
  "title": "RAG에서 chunk size는 어떻게 정하나요?",
  "body": "문서를 나눌 때 chunk size와 overlap 기준이 궁금합니다.",
  "author": "student01",
  "tags": ["RAG", "embedding", "chunking"],
  "comments": [
    {
      "author": "student02",
      "body": "문서 종류에 따라 다르지만 overlap을 조금 두면 맥락 보존에 도움이 됩니다.",
      "created_at": "2026-12-08T10:00:00"
    }
  ],
  "created_at": "2026-12-08T09:30:00"
}
```

**규칙**

- **`_id` → `id`**: ObjectId는 JSON으로 바로 변환되지 않으므로, 응답할 때 `str(_id)`로 바꿔서 `"id"` 필드로 내보냅니다.
- **날짜**: ISO 형식 문자열(`"2026-12-08T09:30:00"`)로 통일합니다. 문자열이어도 정렬과 기간 비교가 올바르게 됩니다.
- **태그**: 문자열 배열. 저장할 때 앞뒤 공백을 제거하고 빈 값은 버립니다.

> 나중에 추가할 컬렉션 (오늘은 만들지 않음): `chunks` (Day 2), `tool_logs` (Day 4), `agent_logs` (Day 5)

### 2-4. API 상세 스펙

#### `GET /api/posts` — 목록

- 최신순 정렬
- **본문과 댓글은 빼고** 목록 화면에 필요한 것만 보냅니다. 댓글 수는 있으면 편합니다.

```json
[
  {
    "id": "6757a1b2...",
    "title": "RAG에서 chunk size는 어떻게 정하나요?",
    "author": "student01",
    "tags": ["RAG", "chunking"],
    "created_at": "2026-12-08T09:30:00",
    "comment_count": 1
  }
]
```

#### `GET /api/posts/<id>` — 상세

- 게시글 전체 + `comments` 배열 (위의 2-3 구조에서 `_id`만 `id`로 바꾼 형태)

#### `POST /api/posts` — 작성

```json
// 요청
{ "title": "...", "body": "...", "author": "student01", "tags": ["RAG", "embedding"] }
```

- `title`, `body`, `author` 필수 (공백만 있는 값도 거부)
- `tags`는 선택, 없으면 빈 배열
- `comments`는 빈 배열, `created_at`은 **서버가** 현재 시각으로 채움
- 성공 시 생성된 게시글 + **201**

#### `POST /api/posts/<id>/comments` — 댓글 작성

```json
// 요청
{ "author": "student02", "body": "..." }
```

- `author`, `body` 필수
- `$push`로 `comments` 배열에 추가
- 성공 시 생성된 댓글 + **201**

#### 오류 응답 규칙 (모든 API 공통)

| 상황 | 상태 코드 | 응답 예시 |
|---|---|---|
| 필수값 누락, 빈 문자열 | 400 | `{"error": "title is required"}` |
| id 형식이 ObjectId가 아님 | 400 | `{"error": "invalid post id"}` |
| id 형식은 맞지만 글이 없음 | 404 | `{"error": "post not found"}` |

> 이 오류 규칙은 Day 4의 **MCP tool 입력값 검증과 오류 응답**에서 그대로 재사용합니다.

### 2-5. seed data 계획

나중 단계의 시연을 위해 **일부러 심어 둘 데이터**가 있습니다.

| 분류 | 개수 | 심어 둘 것 | 쓰이는 곳 |
|---|---|---|---|
| 운영체제/네트워크 | 8 | **프로세스/스레드/문맥 교환** 관련 글 2~3개 | 통합 시나리오 (중복 글 확인) |
| 알고리즘 스터디 | 7 | 일반 질문과 풀이 공유 | RAG 질의응답 |
| RAG/LLM 학습 Q&A | 7 | chunk, embedding 관련 글 | RAG 질의응답 |
| 프로젝트 회고 | 5 | **긴 본문** 3~4개 | chunk 분할 확인 |
| 기타 | 3 | **댓글로 의견이 갈리는 글** | Agent의 운영자 보조 |

- 작성일: 절반 정도는 **최근 일주일 안**으로 → Agent의 주간 리포트
- 댓글: 글마다 0~4개 정도로 다양하게
- 본문 내용은 AI로 생성해도 괜찮습니다 (학습 목표와 관계없는 부분).

### 2-6. README에 반영할 것

Day 1에서 README를 처음 만듭니다. Step 10에서 아래 항목으로 초안을 씁니다.

- [x] 사용 기술: Flask, MongoDB(pymongo), python-dotenv, HTML/CSS/JS(fetch)
- [x] 환경 변수: `MONGO_URI`, `DB_NAME`
- [x] 폴더 구조: `app.py`, `db.py`, `seed.py`, `seed_data.json`, `static/`(HTML 3개, `style.css`, `js/` 4개)
- [x] 실행 방법: MongoDB 실행 → 가상환경과 패키지 설치 → `seed.py` → `flask run`
- [x] 웹 화면, API 목록, 오류 응답 규칙, 데이터 구조(`posts`), seed 데이터 구성

---

## 3. 구현 스텝

각 스텝이 끝나면 **확인** 항목을 실제로 해 보고 다음으로 넘어갑니다. API를 먼저 만들고 curl로 검증한 뒤 화면을 붙이면, 문제가 생겼을 때 서버 쪽인지 화면 쪽인지 바로 구분할 수 있습니다.

### Step 1. 개발 환경 준비

- [x] 로컬 MongoDB 실행 확인 (`mongosh`로 접속되는지)
- [x] Python 가상환경 생성 및 활성화 (`python -m venv venv`)
- [x] `requirements.txt` 작성 후 설치 (`flask`, `pymongo`, `python-dotenv`)
- [x] `.env` 작성: `MONGO_URI=mongodb://localhost:27017`, `DB_NAME=ai_board`
- [x] `.gitignore`에 `.env`, `venv/`, `__pycache__/` 추가

**확인**: `pip list`에 세 패키지가 보이고, `mongosh`로 접속됩니다.

### Step 2. DB 연결 (`db.py`)

- [x] `.env`를 읽어 MongoDB에 연결하고 `posts` 컬렉션 가져오기
- [x] ObjectId를 `id` 문자열로 바꾸는 변환 함수 만들기

**확인**: Python에서 `db.py`를 import해 `posts` 컬렉션의 문서 수를 출력해 봅니다 (처음엔 0).

### Step 3. seed data 넣기 (`seed_data.json`, `seed.py`)

- [x] 2-5 계획에 맞춰 `seed_data.json`에 게시글 30개 이상 작성
- [x] `seed.py`: 기존 데이터를 `delete_many({})`로 지운 뒤 다시 넣기 (여러 번 실행해도 결과가 같도록)
- [x] 넣은 개수 출력

**확인**: `mongosh`에서 `db.posts.countDocuments()`가 30 이상입니다.

### Step 4. 조회 API (`GET /api/posts`, `GET /api/posts/<id>`)

- [x] Flask 앱 기본 뼈대 만들고 실행
- [x] 목록 API: 최신순, 본문/댓글 제외, `comment_count` 포함
- [x] 상세 API: 잘못된 id는 400, 없는 글은 404

**확인**:

```bash
curl http://localhost:5000/api/posts
curl http://localhost:5000/api/posts/<실제_id>
curl http://localhost:5000/api/posts/abc                       # 400
curl http://localhost:5000/api/posts/000000000000000000000000  # 404
```

### Step 5. 작성 API (`POST /api/posts`, `POST /api/posts/<id>/comments`)

- [x] 게시글 작성: 필수값 검증, 태그 정리, `created_at` 서버에서 생성, 201 반환
- [x] 댓글 작성: 필수값 검증, 글 존재 확인, `$push`, 201 반환

**확인**:

```bash
curl -X POST http://localhost:5000/api/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"테스트","body":"본문","author":"me","tags":["test"]}'

curl -X POST http://localhost:5000/api/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"","body":"본문","author":"me"}'                # 400

curl -X POST http://localhost:5000/api/posts/<실제_id>/comments \
  -H "Content-Type: application/json" \
  -d '{"author":"me","body":"댓글입니다"}'
```

### Step 6. 정적 파일 서빙과 fetch 공통 함수

- [x] Flask에서 `static/` 폴더의 HTML을 열 수 있게 설정 (`/`로 접속하면 `index.html`)
- [x] `api.js`: fetch를 감싸서, 오류 응답이면 `error` 메시지를 꺼내 주는 공통 함수 만들기

**확인**: 브라우저에서 `http://localhost:5000/`이 열립니다.

### Step 7. 목록 화면 (`index.html`, `list.js`)

- [x] 페이지가 열리면 `GET /api/posts` 호출
- [x] 제목, 작성자, 태그, 작성일(, 댓글 수) 표시
- [x] 제목 클릭 시 `post.html?id=...`로 이동
- [x] "글쓰기" 버튼 → `write.html`

**확인**: seed 게시글 30개 이상이 최신순으로 보입니다.

### Step 8. 상세 화면 (`post.html`, `post.js`)

- [x] URL의 `id`를 읽어 `GET /api/posts/<id>` 호출
- [x] 제목, 작성자, 태그, 작성일, 본문, 댓글 목록 표시
- [x] 댓글 작성 폼 → `POST /api/posts/<id>/comments` 후 **새로고침 없이** 댓글 목록 갱신
- [x] **AI 요약 버튼 자리** 만들기 (누르면 "준비 중" 표시 정도)

**확인**: 댓글을 쓰면 바로 목록에 나타나고, 페이지를 새로고침해도 남아 있습니다.

### Step 9. 작성 화면 (`write.html`, `write.js`)

- [x] 제목, 본문, 작성자, 태그(쉼표로 구분) 입력 폼
- [x] 저장 → `POST /api/posts` → 성공하면 상세 화면으로 이동
- [x] 오류(400)면 메시지 표시
- [x] **"AI로 점검" 버튼 자리** 만들기 (Day 5에서 연결)

**확인**: 새 글을 쓰면 상세 화면으로 이동하고, 목록 맨 위에 보입니다.

### Step 10. 마무리 점검

- [x] 1-1, 1-2의 Day 1 범위 항목을 모두 체크
- [x] `seed.py`를 다시 실행하면 데이터가 초기 상태로 돌아오는지 확인
- [x] 2-6 목록대로 README 초안 쓰기
- [x] 오늘 막혔던 점과 배운 점 한두 줄 메모 → 5장

---

## 4. Day 1 완료 기준

- [x] 브라우저에서 목록 → 상세 → 댓글 작성 → 글 작성 흐름이 모두 동작한다
- [x] API 4개가 curl로 정상 응답과 오류 응답(400, 404)을 모두 돌려준다
- [x] DB에 게시글 30개 이상이 있고, 시연용 데이터(유사 글, 논쟁 댓글, 최근 날짜, 긴 본문)가 포함되어 있다
- [x] AI 요약 버튼과 "AI로 점검" 버튼 자리가 있다

---

## 5. 배운 점과 한계점

> 최종 README의 "구현하며 배운 점", "한계점과 개선 아이디어"에 골라 옮길 재료입니다.

### 배운 점

- **`fetch`는 400, 404에서 예외를 던지지 않는다.** 네트워크 오류일 때만 예외가 나기 때문에 `res.ok`를 직접 확인해야 한다. 그래서 `api.js`에서 오류 응답이면 서버의 `error` 메시지로 예외를 던지도록 감쌌고, 화면 코드는 `try/catch` 하나로 오류를 표시할 수 있게 됐다.
- **사용자 입력은 `innerHTML`이 아니라 `textContent`로 넣어야 한다.** 제목에 `<img onerror=...>`를 넣어 보니 `textContent`로는 글자 그대로 보였다. 누구나 글을 쓰는 게시판이라 XSS를 막는 기본이다.
- **`<form>` 안의 `<button>`은 기본이 `submit`이다.** "AI로 점검" 버튼에 `type="button"`을 달지 않으면 점검을 누를 때 글이 저장된다.
- **MongoDB의 `ObjectId`는 JSON으로 바로 바뀌지 않는다.** 응답 전에 `_id`를 문자열 `id`로 바꾸는 `to_json` 함수를 만들었다.
- **`MongoClient`는 만들 때가 아니라 첫 쿼리를 보낼 때 접속한다.** MongoDB는 `brew services`로 백그라운드 서비스로 돌고 있어서, 터미널에서 켜지 않아도 연결됐다.
- **"형식이 틀린 id"(400)와 "없는 글"(404)을 구분했다.** `db.py`가 각각 `ValueError`와 `None`으로 알려 주고 `app.py`가 상태 코드로 바꾼다. 데이터 처리와 HTTP 처리를 나누니 Day 4 MCP tool에서도 같은 함수를 쓸 수 있다.
- **`.gitignore`는 브랜치마다 따로 있다.** `main`에 `.gitignore`가 없어서 브랜치를 바꿀 때 `.env`가 변경사항으로 잡혔고, GitHub Desktop이 그걸 stash에 넣어 `.env`가 사라진 것처럼 보였다.
- **브라우저는 JS 파일을 캐시한다.** 파일을 만들기 전에 열어 둔 탭에서는 `apiGet is not defined`가 났고, 강력 새로고침(`Cmd + Shift + R`)으로 해결됐다.

### 한계점과 개선 아이디어

- 회원가입, 로그인이 없어서 작성자를 아무 문자열로나 입력할 수 있습니다.
- 글 수정, 삭제, 페이지네이션, 검색 화면이 없습니다.
- 목록 API가 전체 게시글을 한 번에 보냅니다. 글이 많아지면 페이지네이션이 필요합니다.
- 댓글을 게시글 문서 안에 넣었기 때문에, 댓글이 아주 많아지면 MongoDB 문서 크기 제한(16MB)에 가까워질 수 있습니다. 그때는 `comments` 컬렉션으로 분리해야 합니다.
- 제목, 본문 길이 제한이 없습니다.
- 날짜에 시간대 정보가 없습니다 (서버의 로컬 시각 기준).
