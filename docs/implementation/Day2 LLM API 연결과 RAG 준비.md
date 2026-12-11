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
| 채팅 모델 | **`gpt-6-luna`** (입력 $0.10 / 출력 $0.50, 100만 토큰당) | 현재 가장 저렴한 소형 모델이고, Day 2~5 용도(요약, 태그 추천, 짧은 답변)에는 충분함. `gpt-4o-mini`, `gpt-5-mini` 등은 deprecated라 제외. 모델 이름은 자주 바뀌므로 코드에 고정하지 않고 `.env`의 `OPENAI_CHAT_MODEL`에 적음 (Agent 품질이 아쉬우면 `gpt-6.1-terra`로 바꿔 비교) |
| Embedding 모델 | **`text-embedding-3-large`** (3072차원, $0.13 / 100만 토큰) | 처음엔 `text-embedding-3-small`을 골랐으나 Step 3 실험에서 바꿈. "스레드가 뭐예요?" ↔ "What is a thread?" 유사도가 small **0.13**(관련 없는 문장 0.14보다 낮음) → large **0.73**. 게시판 글에 영어 용어가 섞여 있어 large가 맞음. 30개 색인 비용은 여전히 1센트 미만 |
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
[llm.py]   chunk 텍스트 → embedding              ← OpenAI 호출은 여기서만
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
  "embedding": [0.0123, -0.0456, "... 3072개"],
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

- [x] 사용 기술: + OpenAI API (`openai` SDK 직접 호출), embedding `text-embedding-3-large`
- [x] 환경 변수: + `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL`, `OPENAI_EMBED_MODEL`
- [x] 폴더 구조: + `llm.py`(chat, embed), `rag.py`(문서 변환, chunk 분할), `build_index.py`(색인), `db.py`에 chunks 함수 추가
- [x] 실행 방법: `seed.py` 다음에 `build_index.py` 실행 (seed를 다시 넣으면 색인도 다시)
- [x] 데이터 구조: `chunks` 컬렉션
- [x] RAG 구현 방식 (초안): 문서 형식, chunk 규칙, embedding 저장 방식

---

## 3. 구현 스텝

각 스텝은 **구현 → 이 스텝이 끝나면 되는 것 → 확인** 순서입니다. Day 2는 화면이 없어서 함수가 잘 동작하는지 눈으로 보기 어렵기 때문에, 확인할 곳을 아래처럼 나눕니다.

| 어디서 | 무엇을 확인 |
|---|---|
| **노트북** [`notebooks/day2_check.ipynb`](../../notebooks/day2_check.ipynb) | 새로 만든 **함수**의 입력과 출력 (Step 2~5). 스텝마다 섹션을 추가하고, 셀 하나에 확인 하나 |
| **터미널** | 설치, **스크립트 실행** (Step 1, 6, 7) |
| **mongosh** | DB에 실제로 **저장된 결과** (Step 6) |

### Step 1. OpenAI 준비

**구현**
- [x] OpenAI 플랫폼에서 API 키 발급, 결제 수단 등록, 사용 한도 설정
- [x] 모델 페이지에서 저렴한 소형 채팅 모델을 하나 골라 이름 확인 → `gpt-6-luna`
- [x] `.env`에 세 변수 추가 (`OPENAI_API_KEY`, `OPENAI_CHAT_MODEL=gpt-6-luna`, `OPENAI_EMBED_MODEL=text-embedding-3-large`, Step 3 실험 후 small에서 변경)
- [x] `requirements.txt`에 `openai` 추가 후 설치

**주의**
- `.env`는 이미 `.gitignore`에 있습니다. **키는 절대 커밋하지 않고**, 채팅이나 코드에도 붙여 넣지 않습니다.
- 사용 한도를 낮게 걸고 자동 충전을 꺼 두면, 실수로 반복 호출해도 비용이 커지지 않습니다.
- 예상 비용: 게시글 30개 전체 embedding은 수만 토큰 수준이라 1센트도 들지 않습니다.

**이 스텝이 끝나면**: OpenAI를 호출할 준비(키, 모델 이름, 패키지)가 갖춰집니다. 아직 호출은 하지 않습니다.

**확인** (터미널)

| 확인 | 기대 결과 |
|---|---|
| `pip show openai` | `Name: openai`와 버전이 나옴 |
| `git status` | `.env`가 목록에 **없음** |

### Step 2. LLM 단순 호출 (`llm.py`의 `chat`)

**구현**
- [x] `.env`를 읽어 OpenAI 클라이언트 만들기
- [x] `chat(prompt, system=None)` → 답변 문자열 반환

**이 스텝이 끝나면**: 파이썬에서 `chat("질문")` 한 줄로 LLM 답변을 문자열로 받을 수 있습니다. (RAG의 **생성** 재료)

**확인** (노트북 Step 2 섹션)

| 셀 | 확인 | 기대 결과 |
|---|---|---|
| 모델 이름 | `CHAT_MODEL` | `'gpt-6-luna'` |
| 2-1 기본 호출 | `chat("RAG를 한 문장으로 설명해줘")` | `str` 타입의 한국어 답변 |
| 2-2 지시 비교 | `system` 없이 / 있이 같은 질문 | `system`을 주면 말투와 길이가 지시대로 바뀜 |
| 2-3 틀린 키 | 틀린 키로 만든 임시 클라이언트로 호출 | `AuthenticationError` (401) |

### Step 3. Embedding 호출 (`llm.py`의 `embed`)

**구현**
- [x] `embed(texts)`: 문자열 리스트 → embedding 리스트 (한 번의 요청으로 여러 개, 입력 순서 유지)

**이 스텝이 끝나면**: 문장을 숫자 3072개(의미 좌표)로 바꿀 수 있고, 두 문장이 얼마나 비슷한지 숫자로 비교할 수 있습니다. (RAG의 **검색** 재료)

**확인** (노트북 Step 3 섹션)

| 셀 | 확인 | 기대 결과 |
|---|---|---|
| 3-1 | 문장 3개를 `embed` | 결과 리스트 길이 3 |
| 3-2 | `a[:5]`, `len(a)` | 소수 5개, `3072` |
| 3-3 | `dot([1,2,3], [4,5,6])` | `32` (내적 함수가 맞게 계산됨) |
| 3-4 | 벡터 크기 `dot(a, a) ** 0.5` | 약 `1.0` → 내적 = 코사인 유사도 |
| 3-5 | 세 문장끼리 유사도 | **같은 뜻(a-b)이 가장 높음** (small로 실행한 결과: 0.49 / 0.11 / 0.15) |
| 3-6, 3-7 | 한국어 ↔ 영어 등 직접 실험, small vs large 비교 | large에서 "What is a thread?" 쌍이 기준선보다 확실히 높음 (0.73 vs 0.15) → large로 변경 |

### Step 4. 게시글 → RAG 문서 (`rag.py`의 `post_to_text`)

**구현**
- [x] `post_header(post)`: 머리말 (제목, 태그)
- [x] `post_content(post)`: 내용 (본문, 댓글)
- [x] `post_to_text(post)`: 머리말 + 내용 = 2-3 형식의 RAG 문서 텍스트

**이 스텝이 끝나면**: DB의 게시글 하나를 embedding할 수 있는 **텍스트 한 덩어리**로 바꿀 수 있습니다. API 호출은 없습니다.

**확인** (노트북 Step 4 섹션)

| 확인 | 기대 결과 |
|---|---|
| 댓글이 **있는** 글을 `post_to_text` → `print` | `제목:` / `태그:` / 본문 / `댓글:` 목록 순서로 출력 |
| 댓글이 **없는** 글을 `post_to_text` → `print` | `댓글:` 부분이 없음 |
| 태그가 여러 개인 글 | `태그: 운영체제, 프로세스, 스레드`처럼 쉼표로 이어짐 |
| `post_header`, `post_content`를 따로 출력 | 머리말은 두 줄, 내용은 본문으로 시작 (Step 5에서 내용만 자름) |
| 전체 글의 내용 길이 | 500자 넘는 글이 몇 개인지 확인 (Step 5에서 여러 chunk가 될 글) → **4개** (회고 글 1,170~1,353자, 나머지는 최대 421자) |

### Step 5. Chunk 분할 (`rag.py`의 `split_text`, `make_chunks`)

**구현**
- [x] `split_text(text, size, overlap)`: 글자 수 기준 분할
- [x] `make_chunks(post)`: 머리말 + 분할된 조각 → chunk 문서 목록 (embedding 제외)

**이 스텝이 끝나면**: 게시글 하나를 DB에 넣을 chunk 문서 목록(`post_id`, `post_title`, `chunk_index`, `text`)으로 바꿀 수 있습니다. 아직 embedding과 저장은 하지 않습니다. API 호출은 없습니다.

**확인** (노트북 Step 5 섹션)

| 확인 | 기대 결과 |
|---|---|
| `split_text("가" * 1000, 500, 100)` 같은 가짜 문자열 | 조각 3개, 길이 500 / 500 / 200 (400자 간격) |
| 짧은 Q&A 글의 `make_chunks` | chunk **1개** |
| 긴 회고 글의 `make_chunks` | chunk **여러 개** (PintOS 회고 1,353자 → 4개), 모든 chunk가 `제목:`으로 시작 |
| 이웃한 두 chunk 비교 | 앞 chunk 끝 100자 = 다음 chunk 본문 첫 100자 (overlap) |
| 게시글 30개 전체 chunk 수 | **39** 예상 (일반 26 + 회고 4·3·3·3). 이 숫자를 Step 6에서 다시 비교 → 실제 **39** |

### Step 6. 색인 만들기: chunk + embedding을 DB에 저장 (`db.py` 추가, `build_index.py`)

**구현**
- [x] `db.py`: `chunks` 컬렉션, 전체 게시글 조회(본문, 댓글 포함), chunk 전체 교체 함수
- [x] `build_index.py`: 게시글 전체 → `make_chunks` → `embed` 한 번 → `chunks` 저장 → 글 수와 chunk 수 출력

**이 스텝이 끝나면**: 명령 한 줄(`python build_index.py`)로 게시글 전체가 embedding과 함께 `chunks` 컬렉션에 저장됩니다. Day 3에서 바로 검색할 수 있는 상태입니다.

**확인**

| 어디서 | 확인 | 기대 결과 |
|---|---|---|
| 터미널 | `python build_index.py` | `게시글 30개 → chunk N개 저장` 같은 출력 (N = Step 5에서 센 수) |
| mongosh | `db.chunks.countDocuments()` | N |
| mongosh | `db.chunks.findOne({}, {embedding: 0})` | `post_id`, `post_title`, `chunk_index`, `text`, `indexed_at`이 있음 |
| 노트북 | 저장된 chunk 하나의 `len(embedding)` | `3072` |
| 노트북 | chunk의 `post_id`로 posts 조회 (6-2) | 같은 제목 → `True` |
| 노트북 | (Day 3 미리 보기) 질문으로 top-3 검색 (6-4) | 관련 게시글이 상위에 나옴 → 운영체제 글 3개 (0.51 / 0.48 / 0.48) |
| 주의 | `.env`의 `OPENAI_EMBED_MODEL` | 처음 실행 때 `.env`가 small로 남아 있어 small로 색인됨 → `.env` 수정 후 재실행. **`llm.py` 기본값보다 `.env` 값이 우선** |
| 터미널 | `python build_index.py` **한 번 더** | chunk 수가 그대로 N (중복 저장 안 됨) |

### Step 7. 마무리 점검

**구현**
- [x] 1-1의 Day 2 범위 항목을 모두 체크
- [x] 2-6 목록대로 README 갱신
- [x] 오늘 막혔던 점과 배운 점 메모 → 5장

**이 스텝이 끝나면**: 처음부터 다시 실행해도 같은 상태가 만들어지고, README에 Day 2 내용이 반영됩니다.

**확인** (터미널 + mongosh)

| 확인 | 기대 결과 |
|---|---|
| `python seed.py` → `python build_index.py` 순서로 다시 실행 | 둘 다 오류 없이 끝나고 chunk 수가 N |
| mongosh에서 chunk 하나의 `post_id`로 posts 조회 | 실제 게시글이 나옴 (seed 후 id가 바뀌어도 색인이 새 id를 가리킴) |

---

## 4. Day 2 완료 기준

- [x] `llm.py`로 OpenAI 채팅 호출이 되고 답변이 출력된다
- [x] embedding을 만들 수 있고, 의미가 비슷한 문장끼리 유사도가 더 높게 나온다
- [x] 게시글 30개가 제목, 태그, 본문, 댓글을 포함한 RAG 문서로 변환되고, 긴 글은 여러 chunk로 나뉜다
- [x] `chunks` 컬렉션에 모든 chunk가 embedding과 함께 저장되어 있고, 색인 스크립트를 다시 실행해도 결과가 같다

---

## 5. 배운 점과 한계점

> 최종 README의 "구현하며 배운 점", "한계점과 개선 아이디어"에 골라 옮길 재료입니다.

### 배운 점

- **`.env` 값이 코드의 기본값보다 우선한다.** `llm.py`의 기본값만 large로 바꾸고 `.env`는 small로 둬서 small로 색인됐다. 노트북에서 embedding 길이가 3072인지 확인하는 항목 덕분에 알아챘다.
- **모델 선택은 실험으로 정해야 한다.** small은 "스레드가 뭐예요?" ↔ "What is a thread?"를 관련 없는 문장(0.14)보다도 낮게(0.13) 봤고, large는 0.73으로 확실히 구분했다. 영어 용어가 섞인 게시판이라 large로 바꿨다.
- **유사도는 절대값보다 순위가 중요하다.** 같은 뜻의 문장도 0.49였고, 검색 top-3의 점수 차이는 0.03 이내였다. "0.7 이상이면 관련 있음" 같은 기준을 감으로 정하면 안 된다.
- **embedding은 완전한 문장끼리 비교할 때 강하다.** "context switching 오버헤드" 같은 짧은 구절은 large에서도 구분이 약했다.
- **글자 수로 자르면 단어가 잘린다** (`sleep` → `eep할 수 없다는...`). overlap 100자 덕분에 앞 chunk에는 온전한 문장이 남는다.
- **색인은 embedding을 먼저 하고 지우기를 나중에 한다.** API 호출이 실패해도 이전 색인이 남는다.
- **확인용 코드는 터미널보다 노트북이 낫다.** 터미널에 여러 줄을 붙여 넣으면 무엇이 실행됐는지 보이지 않았다. 노트북에서는 셀 하나에 확인 하나씩, 결과가 코드 바로 아래에 남는다.

### 한계점과 개선 아이디어

- 새 글이나 댓글이 **자동으로 색인되지 않는다.** `build_index.py`를 다시 실행해야 한다. (Day 3에서 다시 판단)
- 실행할 때마다 **전체를 다시 색인**한다. 글이 많아지면 바뀐 글만 색인하는 방식이 필요하다.
- **글자 수 기준 분할**이라 단어와 문장 중간이 잘린다. 문장이나 문단 단위로 자르면 개선된다.
- 긴 글의 마지막 chunk는 대부분 **겹친 내용**일 수 있다 (PintOS 회고 4번째 chunk: 새 내용 53자).
- 짧은 키워드 질문에는 embedding 검색이 약하다. 키워드 검색을 함께 쓰는 **하이브리드 검색**을 고려할 수 있다.
- 유사도를 Python으로 모든 chunk와 계산한다. chunk가 수천 개 이상이면 numpy나 벡터 DB가 필요하다.

