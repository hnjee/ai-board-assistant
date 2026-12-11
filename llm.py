import os

from dotenv import load_dotenv
from openai import OpenAI

# .env를 읽어 환경 변수로 등록
load_dotenv()

CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL")
EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-large")

if not CHAT_MODEL:
    raise RuntimeError("OPENAI_CHAT_MODEL is not set in .env")

# OpenAI 클라이언트: OPENAI_API_KEY 환경 변수를 자동으로 읽음
client = OpenAI()


def chat(prompt, system=None):
    """질문(prompt)을 보내고 답변 문자열을 돌려줌. system은 답변 방식 지시(선택)"""
    params = {"model": CHAT_MODEL, "input": prompt}
    if system:
        params["instructions"] = system     # 역할, 말투, 형식 같은 지시

    response = client.responses.create(**params)
    return response.output_text              # 응답에서 텍스트만 꺼냄


def embed(texts):
    """문자열 리스트 → embedding 리스트 (입력 순서와 같음). 각 embedding은 숫자 3072개 (large 기준)"""
    if isinstance(texts, str):          # 문자열 하나만 들어와도 처리
        texts = [texts]

    response = client.embeddings.create(model=EMBED_MODEL, input=texts)

    items = sorted(response.data, key=lambda item: item.index)   # 입력 순서대로 정렬
    return [item.embedding for item in items]