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

### 2-1. 기술 스택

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

### 2-5. 폴더 구조 (Day 1 기준)

```
ai-board/
├── .env                 # MONGO_URI, DB_NAME
├── .gitignore           # .env, venv/, __pycache__/
├── requirements.txt     # flask, pymongo, python-dotenv
├── app.py               # Flask 앱, API 라우트
├── db.py                # MongoDB 연결, 게시글 조회/저장 함수
├── seed.py              # seed data 30개 이상 넣기
├── seed_data.json       # seed 게시글 내용
└── static/
    ├── index.html       # 목록
    ├── post.html        # 상세 (post.html?id=...)
    ├── write.html       # 작성
    ├── style.css
    └── js/
        ├── api.js       # fetch 공통 함수
        ├── list.js
        ├── post.js
        └── write.js
```

**`db.py`와 `app.py`를 나누는 이유**: 게시글을 조회하고 저장하는 함수를 `db.py`에 모아 두면, Day 4에서 MCP tool(`search_posts`, `get_post`)을 만들 때 Flask 없이 **같은 함수를 그대로 재사용**할 수 있습니다.

### 2-6. seed data 계획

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

- [x] 2-6 계획에 맞춰 `seed_data.json`에 게시글 30개 이상 작성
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
- [x] README 초안에 "실행 방법", "API 목록", "데이터 구조"를 간단히 적어 두기
- [x] 오늘 막혔던 점과 배운 점 한두 줄 메모 (README의 "배운 점" 재료)

---

## 4. Day 1 완료 기준

- [x] 브라우저에서 목록 → 상세 → 댓글 작성 → 글 작성 흐름이 모두 동작한다
- [x] API 4개가 curl로 정상 응답과 오류 응답(400, 404)을 모두 돌려준다
- [x] DB에 게시글 30개 이상이 있고, 시연용 데이터(유사 글, 논쟁 댓글, 최근 날짜, 긴 본문)가 포함되어 있다
- [x] AI 요약 버튼과 "AI로 점검" 버튼 자리가 있다
