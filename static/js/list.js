const listEl = document.getElementById("post-list");
const messageEl = document.getElementById("message");

// 게시글 하나 → <li> 하나
function renderPost(post) {
  const li = document.createElement("li");
  li.className = "post-item";

  // 제목 (클릭하면 상세 화면으로)
  const link = document.createElement("a");
  link.className = "post-title";
  link.href = `post.html?id=${encodeURIComponent(post.id)}`;
  link.textContent = post.title;

  // 작성자 · 작성일 · 댓글 수
  const meta = document.createElement("div");
  meta.className = "post-meta";
  meta.textContent = `${post.author} · ${formatDate(post.created_at)} · 댓글 ${post.comment_count}`;

  // 태그
  const tags = document.createElement("div");
  tags.className = "tags";
  for (const tag of post.tags) {
    const span = document.createElement("span");
    span.className = "tag";
    span.textContent = tag;
    tags.appendChild(span);
  }

  li.append(link, meta, tags);
  return li;
}

async function loadPosts() {
  messageEl.textContent = "불러오는 중...";
  try {
    const posts = await apiGet("/api/posts");
    listEl.replaceChildren(...posts.map(renderPost));
    messageEl.textContent = posts.length === 0 ? "게시글이 없습니다." : "";
  } catch (err) {
    messageEl.textContent = `목록을 불러오지 못했습니다: ${err.message}`;
  }
}

loadPosts();