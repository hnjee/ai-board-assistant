import os

from dotenv import load_dotenv
from pymongo import MongoClient

# 1) .env 파일을 읽어 환경 변수로 등록
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "ai_board")

# 2) MongoDB 연결 → DB → 컬렉션
client = MongoClient(MONGO_URI)
db = client[DB_NAME]
posts = db["posts"]


# 3) MongoDB 문서를 JSON으로 보낼 수 있는 dict로 변환 (_id → id)
def to_json(doc):
    if doc is None:
        return None
    doc = dict(doc)                      # 원본을 건드리지 않도록 복사
    doc["id"] = str(doc.pop("_id"))      # _id를 꺼내 문자열로 바꾸고 id에 넣음
    return doc