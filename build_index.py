from db import get_all_posts, replace_chunks, now_iso
from llm import embed, EMBED_MODEL
from rag import make_chunks


def main():
    posts = get_all_posts()

    # 1) 게시글 → chunk 문서 (아직 embedding 없음)
    chunk_docs = []
    for post in posts:
        chunk_docs.extend(make_chunks(post))

    # 2) 모든 chunk의 text를 요청 한 번으로 embedding
    vectors = embed([c["text"] for c in chunk_docs])

    # 3) chunk마다 embedding과 색인 시각 붙이기
    indexed_at = now_iso()
    for chunk, vector in zip(chunk_docs, vectors):
        chunk["embedding"] = vector
        chunk["indexed_at"] = indexed_at

    # 4) 저장 (기존 chunks는 지우고 새로)
    count = replace_chunks(chunk_docs)
    print(f"게시글 {len(posts)}개 → chunk {count}개 저장 (embedding: {EMBED_MODEL})")


if __name__ == "__main__":
    main()