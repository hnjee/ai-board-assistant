# AI 게시판 도우미

정글 학습 게시판 데이터를 바탕으로 RAG, MCP, Agent를 직접 구현해 보는 학습 프로젝트입니다.
게시판 자체는 최소 기능만 갖추고, 그 위에 AI 도우미 기능을 단계적으로 붙입니다.

| Day | 목표 | 상태 |
|---|---|---|
| Day 1 | 게시판 웹앱 기본 구현 (목록, 상세, 작성, 댓글) | 완료 |
| Day 2 | LLM API 연결과 RAG 준비 (색인: chunk + embedding 저장) | 완료 |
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
| LLM | OpenAI API (`openai` SDK 직접 호출), 채팅 `gpt-6-luna` |
| Embedding | OpenAI `text-embedding-3-large` (3072차원) |
| 벡터 검색 | 별도 벡터 DB 없이 MongoDB에 저장, Python으로 유사도 계산 |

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
OPENAI_API_KEY=sk-...
OPENAI_CHAT_MODEL=gpt-6-luna
OPENAI_EMBED_MODEL=text-embedding-3-large
```

- `OPENAI_API_KEY`는 OpenAI 플랫폼에서 발급합니다. `.env`는 `.gitignore`에 있어 커밋되지 않습니다.
- 모델 이름은 코드가 아니라 `.env`에서 읽습니다. `.env` 값이 `llm.py`의 기본값보다 우선합니다.

### 3. 데이터 넣기와 서버 실행

```bash
python seed.py                              # 게시글 30개로 초기화
python build_index.py                       # RAG 색인 만들기 (chunk 39개 + embedding)
flask --app app run --debug --port 5001
```

- `seed.py`를 다시 실행하면 게시글 `_id`가 바뀌므로 **`build_index.py`도 다시 실행**해야 합니다.
- 웹에서 새 글이나 댓글을 쓴 뒤 검색에 반영하려면 `build_index.py`를 다시 실행합니다.

브라우저에서 http://localhost:5001/ 에 접속합니다.

> macOS는 5000번 포트를 AirPlay 수신기가 사용하므로 5001번을 씁니다.

## 폴더 구조

```
├── app.py            # Flask 앱: API 라우트, 입력 검증, 정적 파일 서빙
├── db.py             # MongoDB 연결, 게시글 조회/저장, chunks 저장 함수
├── llm.py            # OpenAI 호출: chat(), embed()  ← OpenAI를 부르는 유일한 파일
├── rag.py            # 게시글 → RAG 문서 텍스트 → chunk 분할 (API 호출 없음)
├── build_index.py    # 색인: 게시글 → chunk → embedding → chunks 저장
├── seed.py           # seed_data.json을 읽어 posts를 초기화
├── seed_data.json    # seed 게시글 30개
├── notebooks/
│   └── day2_check.ipynb   # Day 2 Step별 함수 확인과 실험 (small vs large 등)
├── docs/
│   ├── implementation/    # Day별 구현 문서 (결정과 이유, Step, 확인)
│   └── study/             # Day별 개념 정리 (팀 스터디용)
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
- OpenAI 호출은 `llm.py`에만 둡니다. 모델이나 회사를 바꿀 때 이 파일만 고치면 됩니다.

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

`ai_board` DB에 컬렉션 두 개를 씁니다.

| 컬렉션 | 내용 | 만드는 곳 |
|---|---|---|
| `posts` | 게시글 원본 (글 1개 = 문서 1개) | `seed.py`, 글쓰기 API |
| `chunks` | RAG 색인 (chunk 1개 = 문서 1개) | `build_index.py` |

### `posts`

댓글과 태그는 게시글 문서 안에 넣었습니다.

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

### `chunks`

```json
{
  "_id": "ObjectId",
  "post_id": "6757a1b2c3d4e5f6a7b8c9d0",
  "post_title": "[회고] PintOS 프로젝트 1 Threads를 마치며",
  "chunk_index": 1,
  "text": "제목: ...\n태그: ...\n\n(내용 400~900자 부분)",
  "embedding": [-0.0101, 0.0045, "... 3072개"],
  "indexed_at": "2026-12-11T11:02:42"
}
```

- `post_id`는 `posts`의 `_id`를 문자열로 저장한 값입니다 (답변 출처 표시용).
- `build_index.py`는 chunks를 지우고 다시 넣기 때문에 여러 번 실행해도 결과가 같습니다.

## RAG 구현 방식

게시판 데이터를 검색해 LLM 답변의 근거로 쓰는 방식입니다. Day 2에서는 검색에 쓸 **색인**까지 만들었습니다.

```
[색인: 미리 한 번]  build_index.py                              ← Day 2
posts → RAG 문서 텍스트 → chunk 분할 → embedding → chunks 저장

[질문할 때마다]     /api/rag/ask                                 ← Day 3 예정
질문 → embedding → chunk들과 유사도 비교 → top-k → LLM에 근거로 전달 → 출처 있는 답변
```

### 1. RAG 문서 형식

게시글의 제목, 태그, 본문, 댓글을 텍스트 하나로 합칩니다. 댓글을 넣어 답이 댓글에 있는 글도 검색되게 했습니다.

```
제목: 프로세스와 스레드는 정확히 뭐가 다른가요?
태그: 운영체제, 프로세스, 스레드

(본문)

댓글:
- student02: (댓글 내용)
```

### 2. chunk 분할

| 항목 | 값 | 이유 |
|---|---|---|
| 기준 | 글자 수 | 한국어에서 토큰 수를 세는 것보다 단순함 |
| 크기 | 500자 | 일반 글(최대 421자)은 자르지 않고, 긴 회고 글(1,170~1,353자)만 나뉨 |
| overlap | 100자 | 경계에서 잘린 문장의 맥락이 한쪽에는 남도록 |
| 머리말 | 모든 chunk 앞에 제목, 태그 | 긴 글의 일부만 검색돼도 어느 글인지 알 수 있도록 |

결과: 게시글 30개 → chunk **39개** (일반 글 26개 + 회고 글 4개가 4·3·3·3개)

### 3. embedding

- `text-embedding-3-large`로 chunk 39개를 **요청 한 번**에 embedding합니다.
- 처음에는 `text-embedding-3-small`을 썼지만, 실험해 보니 한국어 ↔ 영어 같은 뜻의 문장을 구분하지 못해 바꿨습니다.

| 문장 쌍 | small | large |
|---|---|---|
| "스레드가 뭐예요?" ↔ "What is a thread?" | 0.128 | **0.729** |
| "스레드가 뭐예요?" ↔ "오늘 날씨 좋네요" (관련 없음) | 0.142 | 0.151 |

게시판 글에 "context switch", "RAG" 같은 영어 용어가 섞여 있어 large가 맞다고 판단했습니다. 30개 색인 비용은 여전히 1센트 미만입니다.

### 4. 유사도 계산

- OpenAI embedding은 크기가 1로 정규화되어 있어서 **내적이 곧 코사인 유사도**입니다.
- 별도 벡터 DB 없이 Python으로 질문과 모든 chunk의 내적을 계산합니다. chunk 39개 규모에서는 충분히 빠르고, RAG 원리가 코드에 그대로 드러납니다.
- 색인만으로 검색해 본 결과 ("스레드끼리 공유하는 메모리 영역은 어디인가요?"):

```
0.5055  프로세스와 스레드는 정확히 뭐가 다른가요?
0.4834  스레드 전환이 프로세스 전환보다 빠른 이유 정리
0.4775  문맥 교환(context switch) 비용은 정확히 어디서 생기나요?
```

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

