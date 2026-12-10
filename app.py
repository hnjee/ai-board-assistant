from flask import Flask, jsonify, request

import db

app = Flask(__name__, static_folder="static", static_url_path="")
app.json.ensure_ascii = False   # 한글을 \uXXXX가 아니라 그대로 출력


def bad_request(message):
    return jsonify({"error": message}), 400


def read_text(data, field):
    """문자열이고 공백만 있는 게 아니면 strip한 값, 아니면 None"""
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/posts")
def list_posts():
    return jsonify(db.list_posts())


@app.get("/api/posts/<post_id>")
def get_post(post_id):
    try:
        post = db.get_post(post_id)
    except ValueError:
        return jsonify({"error": "invalid post id"}), 400

    if post is None:
        return jsonify({"error": "post not found"}), 404

    return jsonify(post)


@app.post("/api/posts")
def create_post():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad_request("request body must be JSON object")

    fields = {}
    for name in ("title", "body", "author"):
        value = read_text(data, name)
        if value is None:
            return bad_request(f"{name} is required")
        fields[name] = value

    tags = data.get("tags", [])
    if not isinstance(tags, list):
        return bad_request("tags must be a list")

    post = db.create_post(fields["title"], fields["body"], fields["author"], tags)
    return jsonify(post), 201


@app.post("/api/posts/<post_id>/comments")
def create_comment(post_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad_request("request body must be JSON object")

    author = read_text(data, "author")
    if author is None:
        return bad_request("author is required")
    body = read_text(data, "body")
    if body is None:
        return bad_request("body is required")

    try:
        comment = db.add_comment(post_id, author, body)
    except ValueError:
        return bad_request("invalid post id")

    if comment is None:
        return jsonify({"error": "post not found"}), 404

    return jsonify(comment), 201