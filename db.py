import os

from dotenv import load_dotenv
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime

# .env 파일을 읽어 환경 변수로 등록
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "ai_board")

# MongoDB 연결 → DB → 컬렉션
client = MongoClient(MONGO_URI)
db = client[DB_NAME]
posts = db["posts"]
chunks = db["chunks"]


def to_json(doc):
    """MongoDB 문서를 JSON으로 보낼 수 있는 dict로 변환 (_id → id)"""
    if doc is None:
        return None
    doc = dict(doc)                      # 원본을 건드리지 않도록 복사
    doc["id"] = str(doc.pop("_id"))      # _id를 꺼내 문자열로 바꾸고 id에 넣음
    return doc


def now_iso():
    """현재 시각을 2026-12-10T14:03:21 형식 문자열로"""
    return datetime.now().isoformat(timespec="seconds")


def clean_tags(tags):
    """앞뒤 공백 제거, 빈 값과 문자열이 아닌 값은 버림"""
    return [t.strip() for t in tags if isinstance(t, str) and t.strip()]


def list_posts():
    """목록용: 최신순, 본문/댓글 제외, 댓글 수 포함"""
    cursor = posts.find({}, {"body": 0}).sort("created_at", -1)

    result = []
    for doc in cursor:
        item = to_json(doc)
        comments = item.pop("comments", [])      # 댓글 배열을 빼면서
        item["comment_count"] = len(comments)    # 개수만 남김
        result.append(item)
    return result


def get_post(post_id):
    """상세용: 잘못된 id면 ValueError, 없으면 None"""
    if not ObjectId.is_valid(post_id):
        raise ValueError("invalid post id")
    doc = posts.find_one({"_id": ObjectId(post_id)})
    return to_json(doc)


def create_post(title, body, author, tags):
    doc = {
        "title": title,
        "body": body,
        "author": author,
        "tags": clean_tags(tags),
        "comments": [],
        "created_at": now_iso(),
    }
    posts.insert_one(doc)      # 저장하면서 doc에 _id가 자동으로 추가됨
    return to_json(doc)


def add_comment(post_id, author, body):
    """잘못된 id면 ValueError, 글이 없으면 None, 성공하면 댓글 dict"""
    if not ObjectId.is_valid(post_id):
        raise ValueError("invalid post id")

    comment = {"author": author, "body": body, "created_at": now_iso()}
    result = posts.update_one(
        {"_id": ObjectId(post_id)},          # 어떤 글을
        {"$push": {"comments": comment}},    # comments 배열 끝에 추가
    )
    if result.matched_count == 0:            # 조건에 맞는 글이 없었음
        return None
    return comment


def get_all_posts():
    """색인용: 모든 게시글 원본 (본문, 댓글, _id 그대로)"""
    return list(posts.find())


def replace_chunks(chunk_docs):
    """chunks 컬렉션을 비우고 새로 넣음. 저장된 개수를 돌려줌"""
    chunks.delete_many({})
    if chunk_docs:                       # 빈 리스트로 insert_many를 부르면 오류
        chunks.insert_many(chunk_docs)
    return chunks.count_documents({})