# rag.py 맨 위
CHUNK_SIZE = 500      # chunk 하나의 내용 최대 글자 수
CHUNK_OVERLAP = 100   # 이웃한 chunk끼리 겹치는 글자 수

def post_header(post):
    """머리말: 제목과 태그. 모든 chunk 앞에 붙일 부분"""
    tags = ", ".join(post.get("tags", [])) or "없음"
    return f"제목: {post['title']}\n태그: {tags}"


def post_content(post):
    """내용: 본문과 댓글. Step 5에서 길면 잘라 쓸 부분"""
    lines = [post["body"]]

    comments = post.get("comments", [])
    if comments:                                 # 댓글이 있을 때만
        lines.append("")
        lines.append("댓글:")
        for c in comments:
            lines.append(f"- {c['author']}: {c['body']}")

    return "\n".join(lines)


def post_to_text(post):
    """게시글 dict → RAG 문서 텍스트 (머리말 + 빈 줄 + 내용)"""
    return post_header(post) + "\n\n" + post_content(post)


def split_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """text를 size 글자씩 자르되, 이웃한 조각끼리 overlap 글자씩 겹치게 함"""
    if len(text) <= size:
        return [text]                        # 짧으면 자르지 않음

    step = size - overlap                    # 다음 조각 시작 간격 (500 - 100 = 400)
    pieces = []
    for start in range(0, len(text), step):  # 0, 400, 800, 1200, ...
        pieces.append(text[start:start + size])
        if start + size >= len(text):        # 이번 조각이 글 끝에 닿았으면 그만
            break
    return pieces


def make_chunks(post):
    """게시글 하나 → chunk 문서 목록 (embedding은 Step 6에서 붙임)"""
    header = post_header(post)
    pieces = split_text(post_content(post))

    return [
        {
            "post_id": str(post["_id"]),     # ObjectId → 문자열 (출처 표시용)
            "post_title": post["title"],
            "chunk_index": i,                # 이 글의 몇 번째 조각인지 (0부터)
            "text": header + "\n\n" + piece, # 조각마다 머리말을 다시 붙임
        }
        for i, piece in enumerate(pieces)
    ]