# Day 2 개념 정리: LLM API 연결과 RAG 준비

> Day 2를 진행하며 알아야 할 핵심 개념입니다. 기술 선택과 그 이유는 [구현 문서](../implementation/Day2%20LLM%20API%20연결과%20RAG%20준비.md)의 2장에 있습니다.

## 0. 큰 그림

RAG = 자료를 **검색(Retrieval)**하고, 그 자료를 근거로 LLM이 **답변을 생성(Generation)**하는 방식.

```
[색인: 미리 한 번]  ← Day 2
게시글 → 문서 텍스트 → chunk 분할 → embedding → DB 저장

[질문할 때마다]     ← Day 3
질문 → embedding → chunk들과 유사도 비교 → top-k → LLM에 근거로 전달 → 답변
```

Day 2에서 만드는 재료: 생성 담당 `chat()`, 검색 담당 `embed()`, 그리고 저장된 chunk.

---

## 1. LLM API 호출

- 내 서버가 OpenAI 서버에 **HTTP 요청**(키, 모델, 질문)을 보내고 JSON 응답을 받는 것. `openai` SDK가 이 요청을 대신 만들어 줌.
- `input` = 질문, `instructions` = 답변 방식 지시(system prompt), `output_text` = 답변 텍스트.
- API 키는 서버(`.env`)에만 둠. 브라우저 JS에 두면 누구나 키를 볼 수 있음 → 그래서 Flask를 거쳐 호출.

```python
# llm.py
response = client.responses.create(model=CHAT_MODEL, input=prompt, instructions=system)
return response.output_text
```

**생각해 볼 질문**: 같은 질문을 두 번 보내면 답이 같을까?

---

## 2. 토큰

- LLM이 텍스트를 처리하는 단위(단어 조각). 비용은 **토큰 수**로 매겨짐.
- RAG는 검색한 글을 프롬프트에 넣으므로 입력 토큰이 늘어남 → top-k가 클수록 근거는 많아지지만 비용과 응답 시간도 늘어남.

---

## 3. embedding

- 문장을 **의미를 담은 숫자 배열(벡터)**로 바꾼 것. 뜻이 비슷하면 숫자도 비슷함. `text-embedding-3-small`은 숫자 1536개.
- 키워드 검색과의 차이:

| | 키워드 검색 | embedding 검색 |
|---|---|---|
| 질문 | "문맥 교환 비용이 왜 커요?" | 같음 |
| 찾는 방식 | "문맥 교환"이라는 **글자**가 들어간 글 | **뜻이 가까운** 글 |
| 찾는 글 | "context switching 오버헤드" 글은 놓침 | 표현이 달라도 찾음 |

  → RAG의 R(Retrieval, 검색)이 바로 이 부분.
- **같은 모델로 만든 벡터끼리만** 비교할 수 있음. 모델을 바꾸면 전부 다시 색인해야 함.

```python
# llm.py: 여러 문장을 요청 한 번으로 보내고, 입력 순서대로 돌려받음
response = client.embeddings.create(model=EMBED_MODEL, input=texts)
return [item.embedding for item in sorted(response.data, key=lambda i: i.index)]
```

**생각해 볼 질문**: 게시글이 수정되면 그 글의 embedding은 어떻게 해야 할까?

---

## 4. 코사인 유사도

- 두 벡터가 **같은 방향을 가리키는 정도**. 1에 가까울수록 비슷하고, 0이면 관련 없음.

```
코사인 유사도 = (a · b) / (|a| × |b|)
```

- OpenAI embedding은 크기가 1로 맞춰져(정규화) 나옴 → 분모가 1 → **내적(a · b)만 계산하면 됨.**
- Day 3의 top-k 검색 = 질문 벡터와 모든 chunk 벡터의 내적을 구해 큰 순서로 k개 고르기.

**확인 실험** (Step 3)

```bash
python - <<'EOF'
from llm import embed
a, b, c = embed(["프로세스와 스레드 차이", "스레드와 프로세스는 뭐가 달라요", "오늘 점심 메뉴 추천"])
dot = lambda x, y: sum(i * j for i, j in zip(x, y))
print("길이:", len(a), "/ 크기:", round(dot(a, a) ** 0.5, 4))
print("같은 뜻:", round(dot(a, b), 4), "/ 다른 주제:", round(dot(a, c), 4))
EOF
```

결과:

```
벡터 길이: 1536
벡터 크기: 0.9997            ← 거의 1 (정규화되어 있음, 소수점 오차)
같은 뜻   (1-2): 0.4901      ← 가장 높음
다른 주제 (1-3): 0.1112
다른 주제 (2-3): 0.1453
```

- 같은 뜻의 두 문장이 다른 주제보다 **3~4배 높음** → embedding이 의미를 구분함.
- 단, "같은 뜻"인데도 0.49로 1과는 거리가 멂. 유사도의 **절대값보다 순위가 중요**하고, 숫자 범위는 모델마다 다름.

**생각해 볼 질문**: 유사도가 몇 이상이어야 "관련 있다"고 볼까? → Day 3의 "근거가 부족하면 부족하다고 답하기"와 연결
