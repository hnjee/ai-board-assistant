import json
from datetime import datetime, timedelta

from db import posts


def to_iso(dt):
    # 2026-12-10T14:03:21 형식 (마이크로초 제외)
    return dt.isoformat(timespec="seconds")


def build_post(item, now):
    # 1) 글 작성 시각 = 지금 - days_ago일 - 1시간
    created = now - timedelta(days=item["days_ago"], hours=1)

    # 2) 댓글 시각 = 글 작성 시각 + 10분, 20분, 30분 ...
    comments = []
    for i, c in enumerate(item.get("comments", [])):
        comments.append({
            "author": c["author"],
            "body": c["body"],
            "created_at": to_iso(created + timedelta(minutes=10 * (i + 1))),
        })

    # 3) DB에 저장할 문서 (days_ago는 저장하지 않음)
    return {
        "title": item["title"],
        "body": item["body"],
        "author": item["author"],
        "tags": item["tags"],
        "comments": comments,
        "created_at": to_iso(created),
    }


def main():
    with open("seed_data.json", encoding="utf-8") as f:
        items = json.load(f)

    now = datetime.now()
    docs = [build_post(item, now) for item in items]

    posts.delete_many({})               # 기존 데이터 전부 삭제
    result = posts.insert_many(docs)    # 새로 한 번에 삽입
    print(f"inserted {len(result.inserted_ids)} posts")


if __name__ == "__main__":
    main()