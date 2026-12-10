const form = document.getElementById("post-form");
const titleInput = document.getElementById("title");
const authorInput = document.getElementById("author");
const bodyInput = document.getElementById("body");
const tagsInput = document.getElementById("tags");
const submitButton = document.getElementById("submit-button");
const errorEl = document.getElementById("form-error");
const checkButton = document.getElementById("check-button");
const checkResultEl = document.getElementById("check-result");

// "운영체제, 스레드, ,  " → ["운영체제", "스레드"]
function parseTags(text) {
  return text
    .split(",")
    .map((tag) => tag.trim())
    .filter((tag) => tag !== "");
}

// 저장
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorEl.textContent = "";
  submitButton.disabled = true;

  try {
    const post = await apiPost("/api/posts", {
      title: titleInput.value,
      body: bodyInput.value,
      author: authorInput.value,
      tags: parseTags(tagsInput.value),
    });
    // 성공: 서버가 돌려준 새 글의 id로 상세 화면 이동
    location.href = `post.html?id=${encodeURIComponent(post.id)}`;
  } catch (err) {
    errorEl.textContent = err.message;
    submitButton.disabled = false;   // 실패했을 때만 다시 누를 수 있게
  }
});

// AI로 점검 버튼 자리 (Day 5에서 /api/agent/run 연결)
checkButton.addEventListener("click", () => {
  checkResultEl.textContent = "AI 점검 기능은 준비 중입니다.";
});