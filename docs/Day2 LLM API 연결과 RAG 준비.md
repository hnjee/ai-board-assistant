# Day 2. LLM API 연결과 RAG 준비

> **오늘의 목표**: 단순 LLM 호출이 되고, 게시글을 RAG 문서로 변환한다.
>
> 오늘은 RAG의 **재료를 만드는 날**입니다. 게시글을 chunk로 나누고 embedding을 붙여 DB에 저장하는 데까지 합니다. 검색해서 답변을 만드는 것은 Day 3에서 합니다.

---

## 1. 요구사항 (과제 가이드 기준)

### 1-1. RAG 필수 구현 항목과 Day 2 범위

| 가이드 필수 항목 | Day 2 범위 |
|---|---|
| (전제) LLM API 단순 호출 | 구현 |
| 게시글의 제목, 본문, 태그, 댓글을 RAG 문서로 변환 | 구현 |
| 긴 본문은 chunk로 분할 | 구현 |
| 각 chunk의 embedding 생성 | 구현 |
| 질문 embedding과 chunk embedding을 비교해 top-k 검색 | Day 3 |
| 검색된 게시글을 context로 넣어 LLM 답변 생성 | Day 3 |
| 답변에 참고한 게시글 ID와 제목 표시 | Day 3 |
| 관련 게시글이 부족하면 근거가 부족하다고 답하기 | Day 3 |

### 1-2. 범위 밖 (하지 않는 것)

- `/api/rag/ask` API, AI 도우미 화면 → Day 3
- AI 요약 버튼, "AI로 점검" 버튼 연결 → Day 4~5
- 새 글이나 댓글을 쓸 때 chunk 자동 갱신 → 오늘은 **색인 스크립트를 다시 실행**하는 방식만 씀 (Day 3에서 다시 판단)
- LangChain으로 바꿔 보기 → 필수 기능을 끝낸 뒤 여유가 있으면 `rag_langchain.py`로 따로 만들어 비교

---

## 2. 개발을 위해 정한 것

> 이 장에는 **Day 2에서 내린 결정과 그 이유**를 적습니다. 기술 스택, 환경 변수, 폴더 구조, 실행 방법의 **현재 전체 상태는 README**에서 관리하고, 여기서는 README에 반영할 것만 2-6에 정리합니다.

### 2-1. 선택한 기술과 이유

| 구분 | 선택 | 이유 |
|---|---|---|
| LLM API | **OpenAI** (`openai` Python SDK, 직접 호출) | 가이드 권장, 키 하나로 채팅과 embedding을 모두 사용. 프레임워크 없이 RAG 각 단계를 직접 구현 |
| 채팅 모델 | `.env`의 `OPENAI_CHAT_MODEL` | 모델 이름이 자주 바뀌므로 코드에 고정하지 않음. 저렴한 소형 모델 사용 |
| Embedding 모델 | `text-embedding-3-small` (1536차원) | 가장 저렴한 OpenAI embedding 모델, 한국어 지원 |
| 저장 | **MongoDB `chunks` 컬렉션** | Day 1 계획 그대로. chunk 원문과 embedding 배열을 한 문서에 저장 |
| 검색 (Day 3) | Python으로 코사인 유사도 직접 계산 | 벡터 DB 없이 RAG 원리가 코드에 그대로 보임. 30개 규모에서는 충분히 빠름 |
| Chunk 방식 | 글 하나 = 문서 하나, 길면 글자 수 기준 분할 | 단순하고, 짧은 글은 chunk 1개로 맥락이 온전히 유지됨 |

### 2-2. 구조 원칙

```
[build_index.py]  색인 스크립트 (seed.py처럼 실행 시 전체를 다시 만듦)
     │ db.py에서 posts 전체를 읽음
     ▼
[rag.py]   게시글 → RAG 문서 텍스트 → chunk 목록     ← API 호출 없음 (순수 함수)
     │
     ▼
[llm.py]   chunk 텍스트 → embedding                  ← OpenAI 호출은 여기서만
     │
     ▼
[db.py]    chunks 컬렉션에 저장
```

- **`llm.py`에서만 OpenAI를 호출합니다.** 나중에 모델이나 회사를 바꾸거나 LangChain으로 바꿔 볼 때도 이 파일만 고치면 됩니다.
- **`rag.py`는 API를 호출하지 않습니다.** chunk 분할은 비용 없이 몇 번이고 돌려 보며 확인할 수 있습니다.
- `db.py`에 chunks 관련 함수를 추가합니다. Day 3 검색과 Day 4 MCP tool에서 재사용합니다.

### 2-3. RAG 문서 형식 (게시글 → 텍스트)

가이드 요구대로 **제목, 태그, 본문, 댓글**을 하나의 텍스트로 합칩니다.

```
제목: 프로세스와 스레드는 정확히 뭐가 다른가요?
태그: 운영체제, 프로세스, 스레드

(본문)

댓글:
- student02: (댓글 내용)
- student05: (댓글 내용)
```

- 댓글이 없으면 `댓글:` 부분은 생략합니다.
- 댓글을 넣는 이유: "논쟁이 있는 글", "결론이 난 질문"처럼 **답이 댓글에 있는 경우**에도 검색되게 하려는 것입니다.

### 2-4. Chunk 분할 규칙

| 항목 | 값 | 이유 |
|---|---|---|
| 기준 | 글자 수 | 한국어에서 토큰 수를 세는 것보다 단순함 |
| `CHUNK_SIZE` | 500자 | 짧은 Q&A 글은 chunk 1개, 긴 회고 글은 여러 개로 나뉘는 정도 |
| `CHUNK_OVERLAP` | 100자 | 문장이 경계에서 잘려도 앞뒤 맥락이 남도록 |
| 머리말 | 모든 chunk 앞에 `제목:` / `태그:` 줄을 붙임 | 회고 글의 3번째 chunk만 검색돼도 어느 글인지 알 수 있도록 |

- 머리말을 뺀 나머지(본문 + 댓글)를 500자씩, 400자 간격으로 자릅니다.
- 500자 이하인 글은 자르지 않고 chunk 1개입니다.

### 2-5. 데이터 구조: `chunks` 컬렉션

```json
{
  "_id": ObjectId("..."),
  "post_id": "6757a1b2c3d4e5f6a7b8c9d0",
  "post_title": "프로세스와 스레드는 정확히 뭐가 다른가요?",
  "chunk_index": 0,
  "text": "제목: 프로세스와 스레드는...\n태그: ...\n\n(본문 일부)",
  "embedding": [0.0123, -0.0456, "... 1536개"],
  "indexed_at": "2026-12-10T15:00:00"
}
```

**규칙**

- `post_id`는 posts의 `_id`를 **문자열**로 저장합니다 (응답의 `id`와 같은 값, 답변 출처 표시용).
- `post_title`을 같이 저장해 두면 Day 3에서 출처를 표시할 때 posts를 다시 조회하지 않아도 됩니다.
- `embedding`은 숫자 배열 그대로 저장합니다.
- `build_index.py`는 `delete_many({})` 후 다시 넣습니다. 여러 번 실행해도 결과가 같습니다.
- `seed.py`를 다시 실행하면 게시글 `_id`가 바뀌므로 **`build_index.py`도 다시 실행해야 합니다.**

### 2-6. README에 반영할 것

Step 7에서 아래 항목을 README에 한 번에 반영합니다.

- [ ] 사용 기술: + OpenAI API (`openai` SDK 직접 호출), embedding `text-embedding-3-small`
- [ ] 환경 변수: + `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL`, `OPENAI_EMBED_MODEL`
- [ ] 폴더 구조: + `llm.py`(chat, embed), `rag.py`(문서 변환, chunk 분할), `build_index.py`(색인), `db.py`에 chunks 함수 추가
- [ ] 실행 방법: `seed.py` 다음에 `build_index.py` 실행 (seed를 다시 넣으면 색인도 다시)
- [ ] 데이터 구조: `chunks` 컬렉션
- [ ] RAG 구현 방식 (초안): 문서 형식, chunk 규칙, embedding 저장 방식

---

## 3. 구현 스텝

### Step 1. OpenAI 준비

- [ ] OpenAI 플랫폼에서 API 키 발급, 결제 수단 등록, 사용 한도 설정
- [ ] 모델 페이지에서 저렴한 소형 채팅 모델을 하나 골라 이름 확인
- [ ] `.env`에 세 변수 추가 (`OPENAI_API_KEY`, `OPENAI_CHAT_MODEL`, `OPENAI_EMBED_MODEL=text-embedding-3-small`)
- [ ] `requirements.txt`에 `openai` 추가 후 설치

**주의**
- `.env`는 이미 `.gitignore`에 있습니다. **키는 절대 커밋하지 않고**, 채팅이나 코드에도 붙여 넣지 않습니다.
- 사용 한도를 낮게 걸어 두면 실수로 반복 호출해도 비용이 커지지 않습니다.
- 예상 비용: 게시글 30개 전체 embedding은 수만 토큰 수준이라 1센트도 들지 않습니다.

**확인**: `pip list`에 `openai`가 보이고, `git status`에 `.env`가 나타나지 않습니다.

### Step 2. LLM 단순 호출 (`llm.py`의 `chat`)

- [ ] `.env`를 읽어 OpenAI 클라이언트 만들기
- [ ] `chat(prompt, system=None)` → 답변 문자열 반환

**확인**: 터미널에서 질문 하나를 보내 한국어 답변이 출력됩니다. 키를 일부러 틀리게 바꾸면 인증 오류가 나는 것도 확인합니다 (확인 후 원래대로).

### Step 3. Embedding 호출 (`llm.py`의 `embed`)

- [ ] `embed(texts)`: 문자열 리스트 → embedding 리스트 (한 번의 요청으로 여러 개)

**확인**:
- 벡터 길이가 1536입니다.
- "프로세스와 스레드 차이" / "스레드와 프로세스는 뭐가 달라요" / "오늘 점심 메뉴 추천"을 embedding해서, 앞의 두 문장끼리의 유사도가 세 번째 문장과의 유사도보다 높습니다 (Day 3 검색의 원리를 미리 확인).

### Step 4. 게시글 → RAG 문서 (`rag.py`의 `post_to_text`)

- [ ] 2-3 형식대로 제목, 태그, 본문, 댓글을 하나의 텍스트로 만들기

**확인**: 댓글이 있는 글과 없는 글을 하나씩 출력해 형식이 맞는지 봅니다.

### Step 5. Chunk 분할 (`rag.py`의 `split_text`, `make_chunks`)

- [ ] `split_text(text, size, overlap)`: 글자 수 기준 분할
- [ ] `make_chunks(post)`: 머리말 + 분할된 조각 → chunk 문서 목록 (embedding 제외)

**확인** (API 호출 없음):
- 짧은 Q&A 글은 chunk 1개, 긴 회고 글은 여러 개입니다.
- 앞 chunk의 마지막 100자와 다음 chunk의 첫 100자(머리말 제외)가 같습니다.
- 30개 전체의 chunk 수를 출력해 봅니다 (30보다 큼).

### Step 6. 색인 저장 (`db.py` 추가, `build_index.py`)

- [ ] `db.py`: `chunks` 컬렉션, 전체 게시글 조회(본문, 댓글 포함), chunk 전체 교체 함수
- [ ] `build_index.py`: 게시글 전체 → `make_chunks` → `embed` 한 번 → `chunks` 저장 → 글 수와 chunk 수 출력

**확인**:
- `mongosh`에서 `db.chunks.countDocuments()`가 Step 5에서 센 수와 같습니다.
- `db.chunks.findOne()`에 `post_id`, `post_title`, `text`, `embedding`이 있고, embedding 길이가 1536입니다.
- `build_index.py`를 다시 실행해도 chunk 수가 그대로입니다.

### Step 7. 마무리 점검

- [ ] 1-1의 Day 2 범위 항목을 모두 체크
- [ ] `seed.py` → `build_index.py` 순서로 다시 실행해도 정상인지 확인
- [ ] 2-6 목록대로 README 갱신
- [ ] 오늘 막혔던 점과 배운 점 메모

---

## 4. Day 2 완료 기준

- [ ] `llm.py`로 OpenAI 채팅 호출이 되고 답변이 출력된다
- [ ] embedding을 만들 수 있고, 의미가 비슷한 문장끼리 유사도가 더 높게 나온다
- [ ] 게시글 30개가 제목, 태그, 본문, 댓글을 포함한 RAG 문서로 변환되고, 긴 글은 여러 chunk로 나뉜다
- [ ] `chunks` 컬렉션에 모든 chunk가 embedding과 함께 저장되어 있고, 색인 스크립트를 다시 실행해도 결과가 같다
