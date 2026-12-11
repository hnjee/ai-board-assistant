# Day 1 개념 정리: 게시판 웹앱 기본 구현

> Day 1을 진행하며 알아야 할 핵심 개념입니다. 기술 선택, 데이터 구조, API 스펙은 [구현 문서](../Day1%20게시판%20웹앱%20기본구현.md)의 2장에 있습니다.

## 0. 큰 그림

```
[브라우저]  HTML이 화면 틀, JS가 fetch로 데이터를 받아 채움
     │  HTTP 요청 (GET /api/posts)          ▲  HTTP 응답 (상태 코드 + JSON)
     ▼                                      │
[Flask]     URL → 함수 연결, 입력 검증, 상태 코드 결정
     │  pymongo
     ▼
[MongoDB]   게시글 문서 저장/조회
```

Day 1에서 만드는 것: 데이터를 주고받는 **API**와 그 API를 부르는 **화면**. Day 2~5의 AI 기능은 모두 이 위에 붙습니다.

---

## 1. HTTP 요청과 응답

- 브라우저(또는 curl)가 **메서드 + 경로 + (본문)**을 보내면, 서버는 **상태 코드 + 본문**을 돌려줌.
- 메서드: `GET` = 가져오기, `POST` = 새로 만들기. 같은 경로(`/api/posts`)라도 메서드가 다르면 다른 기능.
- 상태 코드: 숫자만 봐도 결과를 알 수 있게 하는 약속.

| 코드 | 뜻 | 이 프로젝트에서 |
|---|---|---|
| 200 | 성공 | 목록, 상세 조회 |
| 201 | 새로 만들었음 | 글 작성, 댓글 작성 |
| 400 | 요청이 잘못됨 (클라이언트 탓) | 필수값 누락, id 형식 오류 |
| 404 | 대상이 없음 | 형식은 맞지만 없는 글 |
| 500 | 서버 코드 오류 (서버 탓) | 예외를 처리하지 않았을 때 |

- JSON을 보낼 때는 `Content-Type: application/json` 헤더로 "본문이 JSON"이라고 알려야 서버가 JSON으로 읽음.

```bash
curl -i -X POST http://localhost:5001/api/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"t","body":"b","author":"a"}'      # -i: 상태 코드와 헤더도 출력
```

**생각해 볼 질문**: `GET /api/posts`는 여러 번 보내도 결과가 같은데, `POST /api/posts`를 두 번 보내면 어떻게 될까?

---

## 2. Flask 라우팅

- 데코레이터 `@app.get("/경로")`가 **URL과 함수를 연결**. 요청이 오면 그 함수가 실행되고, 반환값이 응답이 됨.
- `<post_id>`처럼 꺾쇠로 쓴 부분은 URL의 그 자리 값이 함수 인자로 들어옴.
- `return 값, 상태코드` 튜플로 상태 코드를 정함 (생략하면 200).
- 요청 본문은 `request.get_json()`으로 읽음. `silent=True`면 JSON이 아닐 때 예외 대신 `None`.

```python
@app.get("/api/posts/<post_id>")          # /api/posts/abc → post_id == "abc"
def get_post(post_id):
    try:
        post = db.get_post(post_id)
    except ValueError:
        return jsonify({"error": "invalid post id"}), 400
    if post is None:
        return jsonify({"error": "post not found"}), 404
    return jsonify(post)
```

- 정적 파일: `static_url_path=""`로 두면 `static/js/api.js`가 `/js/api.js` 주소로 열림. `/api/...`처럼 **고정된 경로가 먼저** 매칭되어 API와 충돌하지 않음.

---

## 3. MongoDB와 pymongo

- **문서(document)** = JSON처럼 생긴 데이터 하나, **컬렉션** = 문서 묶음. 미리 테이블을 만들지 않아도 **처음 넣을 때 자동 생성**됨.
- 모든 문서는 `_id`(ObjectId)를 가짐. 문자열이 아니라 객체라서 JSON 응답 전에 `str()`로 바꿔야 함.
- `MongoClient(...)`는 만들 때가 아니라 **첫 쿼리를 보낼 때 접속**함. MongoDB가 꺼져 있으면 그때 약 30초 뒤 `ServerSelectionTimeoutError`.

| 하고 싶은 것 | pymongo |
|---|---|
| 조건으로 여러 개 찾기, 필드 빼기, 정렬 | `posts.find({}, {"body": 0}).sort("created_at", -1)` |
| 하나 찾기 | `posts.find_one({"_id": ObjectId(post_id)})` |
| 넣기 (`doc`에 `_id`가 자동으로 채워짐) | `posts.insert_one(doc)` |
| 배열 끝에 원소 추가 | `posts.update_one({"_id": ...}, {"$push": {"comments": c}})` |
| 전부 지우기 | `posts.delete_many({})` |

- `update_one`의 결과 `matched_count`가 0이면 조건에 맞는 문서가 없었다는 뜻 → "글 존재 확인 + 댓글 추가"를 쿼리 한 번으로.

**생각해 볼 질문**: 목록 API는 매번 댓글 배열 길이를 세서 `comment_count`를 만든다. 문서에 `comment_count` 필드를 따로 저장해 두면 무엇이 좋아지고, 무엇을 조심해야 할까?

---

## 4. fetch와 async/await

- `fetch(url, options)`는 브라우저 내장 HTTP 요청 함수. 결과를 바로 주지 않고 **Promise**(나중에 줄게)를 돌려줌.
- `await`는 Promise의 결과가 올 때까지 기다렸다가 다음 줄을 실행. `await`를 쓰는 함수는 `async`로 선언.
- **`fetch`는 400, 404에서도 예외를 던지지 않음.** 네트워크가 끊겼을 때만 예외. 그래서 `res.ok`(200~299이면 true)를 직접 확인해야 함.

```javascript
// static/js/api.js
async function request(path, options) {
  const res = await fetch(path, options);
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error((data && data.error) || `요청 실패 (${res.status})`);
  }
  return data;
}
```

- 이렇게 감싸 두면 화면 코드는 `try { await apiGet(...) } catch (err) { err.message 표시 }`만 하면 됨.

**생각해 볼 질문**: Flask 서버를 끈 상태에서 목록 화면이 `apiGet`을 호출하면, 화면에는 어떤 메시지가 보일까?

---

## 5. DOM 조작과 XSS

- **DOM** = 브라우저가 HTML을 읽어 만든 객체 트리. JS로 요소를 찾고(`getElementById`), 만들고(`createElement`), 붙임(`append`).
- 사용자 입력을 화면에 넣는 두 가지 방법:
  - `innerHTML = 값` → 값을 **HTML로 해석**. 값에 `<script>`, `onerror=...`가 있으면 **실행됨**.
  - `textContent = 값` → 값을 **글자 그대로** 표시.
- **XSS**: 공격자가 저장한 글 속 코드가 **그 글을 보는 다른 사람의 브라우저에서 실행**되는 것. 누구나 글을 쓰는 게시판이라 사용자 입력은 전부 `textContent`로 넣음.

```javascript
const link = document.createElement("a");
link.href = `post.html?id=${encodeURIComponent(post.id)}`;
link.textContent = post.title;          // innerHTML이 아니라 textContent
```

**확인 실험**

```bash
curl -X POST http://localhost:5001/api/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"<b>굵게</b><img src=x onerror=alert(1)>","body":"xss","author":"tester"}'
```

목록을 새로고침하면 제목이 태그 글자 그대로 보이고 alert가 뜨지 않음. (확인 후 `python seed.py`로 초기화)

Console에서 비교해 보기: `document.body.innerHTML += '<img src=x onerror=alert(1)>'` → alert가 뜸.

---

## 6. form의 기본 동작과 검증 위치

- `<form>`을 제출하면 브라우저는 **페이지를 새로 불러오는 게 기본**. `event.preventDefault()`로 막아야 fetch로 보내고 화면 일부만 바꿀 수 있음.
- form 안의 `<button>`은 `type`을 안 쓰면 **기본값이 `submit`**. "AI로 점검"처럼 제출이 아닌 버튼은 `type="button"`.

```javascript
form.addEventListener("submit", async (event) => {
  event.preventDefault();          // 새로고침 막기
  submitButton.disabled = true;    // 처리 중 중복 클릭 방지
  // ... apiPost 후 성공하면 이동, 실패하면 메시지 + 버튼 다시 활성화
});
```

- 화면 검증(`required`)은 **사용자 편의**, 서버 검증(`read_text`, 400 응답)은 **실제 방어**. curl이나 Day 4의 tool처럼 화면을 거치지 않는 요청도 있으므로 서버 검증은 항상 필요.

**생각해 볼 질문**: 제목에 스페이스만 넣으면 `required`는 통과한다. 이 값은 어디에서 막히고, 사용자에게는 어떻게 보일까?
