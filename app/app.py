import os
import json
import socket
from flask import Flask, jsonify, request
import redis

app = Flask(__name__)

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
APP_ENV = os.environ.get("APP_ENV", "local")

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True, socket_connect_timeout=2)


@app.route("/healthz")
def healthz():
    return jsonify(status="ok", hostname=socket.gethostname(), env=APP_ENV), 200


@app.route("/readyz")
def readyz():
    try:
        r.ping()
        return jsonify(status="ready"), 200
    except redis.exceptions.RedisError:
        return jsonify(status="not-ready"), 503


@app.route("/tasks", methods=["GET"])
def list_tasks():
    tasks = r.lrange("tasks", 0, -1)
    return jsonify(tasks=[json.loads(t) for t in tasks], env=APP_ENV, host=socket.gethostname())


@app.route("/tasks", methods=["POST"])
def add_task():
    payload = request.get_json(force=True)
    title = payload.get("title", "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    task = {"title": title, "done": False}
    r.rpush("tasks", json.dumps(task))
    return jsonify(task=task), 201


@app.route("/")
def index():
    return jsonify(
        message="TaskBoard API is running",
        env=APP_ENV,
        hostname=socket.gethostname(),
        endpoints=["/healthz", "/readyz", "/tasks"],
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
