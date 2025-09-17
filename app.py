from flask import Flask, jsonify, request
from cache import Cache
from models import db, Post
from dotenv import load_dotenv
import os

env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(env_path, override=True)

from config import Config

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# Redis cache (use env var if you prefer)
cache = Cache(redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"))

@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200

@app.route("/")
def home():
    return "Hello, Flask + Redis + Postgres!", 200

@app.route("/post", methods=["POST"])
def create_post():
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({"status": "error", "message": "Missing JSON body"}), 400

    required = ("id", "title", "content", "author")
    missing = [f for f in required if f not in data]
    if missing:
        return jsonify({"status": "error", "message": f"Missing fields: {', '.join(missing)}"}), 400

    # Validate id (integer)
    try:
        post_id = int(data["id"])
    except (ValueError, TypeError):
        return jsonify({"status": "error", "message": "id must be an integer"}), 400

    # Check existence
    existing = db.session.get(Post, post_id)
    if existing:
        return jsonify({"status": "error", "message": "Post already exists"}), 400

    post = Post(
        id=post_id,
        title=data["title"],
        content=data["content"],
        author=data["author"]
    )
    db.session.add(post)
    db.session.commit()

    cache.set_item(str(post.id), post.to_dict())
    return jsonify(post.to_dict()), 201

@app.route("/post/<id>", methods=["GET"])
def get_post(id):
    try:
        pid = int(id)
    except ValueError:
        return jsonify({"status": "error", "message": "invalid post id"}), 400

    cached = cache.get_item(str(pid))
    if cached:
        return jsonify({"source": "cache", "data": cached}), 200

    post = db.session.get(Post, pid)
    if not post:
        return jsonify({"status": "error", "message": "Post not found"}), 404

    cache.set_item(str(post.id), post.to_dict())
    return jsonify({"source": "db", "data": post.to_dict()}), 200

@app.route("/post/<id>", methods=["DELETE"])
def delete_post(id):
    try:
        pid = int(id)
    except ValueError:
        return jsonify({"status": "error", "message": "invalid post id"}), 400

    post = db.session.get(Post, pid)
    if not post:
        return jsonify({"status": "error", "message": "Post not found"}), 404

    db.session.delete(post)
    db.session.commit()

    try:
        cache.delete_item(str(pid))
    except Exception:
        pass

    return jsonify({"status": "ok", "message": "Post deleted", "id": pid}), 200

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
