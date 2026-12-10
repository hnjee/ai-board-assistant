// 1) 주소에서 id 읽기: post.html?id=6757... → "6757..."
const postId = new URLSearchParams(location.search).get("id");

const messageEl = document.getElementById("message");
const postEl = document.getElementById("post");
const titleEl = document.getElementById("post-title");
const metaEl = document.getElementById("post-meta");
const tagsEl = document.getElementById("post-tags");
const bodyEl = document.getElementById("post-body");
const commentCountEl = document.getElementById("comment-count");
const commentListEl = document.getElementById("comment-list");
const commentForm = document.getElementById("comment-form");
const commentAuthorInput = document.getElementById("comment-author");
const commentBodyInput = document.getElementById("comment-body");
const commentSubmit = document.getElementById("comment-submit");
const commentErrorEl = document.getElementById("comment-error");
const summaryButton = document.getElementById("summary-button");
const summaryResultEl = document.getElementById("summary-result");

// 화면에 보여 줄 댓글 배열 (새 댓글을 쓰면 여기에 추가)
let comments = [];

function renderComment(comment) {
  const li = document.createElement("li");
  li.className = "comment";

  const meta = document.createElement("div");
  meta.className = "post-meta";
  meta.textContent = `${comment.author} · ${formatDate(comment.created_at)}`;

  const body = document.createElement("div");
  body.className = "comment-body";
  body.textContent = comment.body;

  li.append(meta, body);
  return li;
}

function renderComments() {
  commentListEl.replaceChildren(...comments.map(renderComment));
  commentCountEl.textContent = comments.length;
}

function renderPost(post) {
  document.title = `${post.title} - AI 게시판`;
  titleEl.textContent = post.title;
  metaEl.textContent = `${post.author} · ${formatDate(post.created_at)}`;

  tagsEl.replaceChildren(...post.tags.map((tag) => {
    const span = document.createElement("span");
    span.className = "tag";
    span.textContent = tag;
    return span;
  }));

  bodyEl.textContent = post.body;

  comments = post.comments;
  renderComments();

  postEl.hidden = false;
}

// 2) 게시글 불러오기
async function loadPost() {
  if (!postId) {
    messageEl.textContent = "게시글 id가 없습니다.";
    return;
  }
  messageEl.textContent = "불러오는 중...";
  try {
    const post = await apiGet(`/api/posts/${encodeURIComponent(postId)}`);
    renderPost(post);
    messageEl.textContent = "";
  } catch (err) {
    messageEl.textContent = `게시글을 불러오지 못했습니다: ${err.message}`;
  }
}

// 3) 댓글 작성
commentForm.addEventListener("submit", async (event) => {
  event.preventDefault();               // 폼 기본 동작(페이지 새로고침) 막기
  commentErrorEl.textContent = "";
  commentSubmit.disabled = true;        // 처리 중 중복 클릭 방지

  try {
    const comment = await apiPost(`/api/posts/${encodeURIComponent(postId)}/comments`, {
      author: commentAuthorInput.value,
      body: commentBodyInput.value,
    });
    comments.push(comment);             // 서버가 돌려준 댓글을 배열에 추가하고
    renderComments();                   // 목록만 다시 그림
    commentBodyInput.value = "";        // 내용 칸만 비움 (작성자는 유지)
  } catch (err) {
    commentErrorEl.textContent = err.message;
  } finally {
    commentSubmit.disabled = false;
  }
});

// 4) AI 요약 버튼 자리
summaryButton.addEventListener("click", () => {
  summaryResultEl.textContent = "AI 요약 기능은 준비 중입니다.";
});

loadPost();