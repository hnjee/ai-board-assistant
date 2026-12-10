// 모든 API 호출이 거치는 함수
// 성공하면 JSON 데이터를 돌려주고, 실패하면 서버의 error 메시지로 예외를 던진다
async function request(path, options) {
  const res = await fetch(path, options);
  const data = await res.json().catch(() => null);

  if (!res.ok) {
    throw new Error((data && data.error) || `요청 실패 (${res.status})`);
  }
  return data;
}

function apiGet(path) {
  return request(path);
}

function apiPost(path, body) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

// "2026-12-10T14:03:21" → "2026-12-10 14:03"
function formatDate(iso) {
  return iso ? iso.slice(0, 16).replace("T", " ") : "";
}