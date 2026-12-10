from flask import Flask, jsonify

import db

app = Flask(__name__)
app.json.ensure_ascii = False   # 한글을 \uXXXX가 아니라 그대로 출력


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