import json
import os
import sqlite3
import time
from pathlib import Path

import bcrypt
import jwt
import requests
from dotenv import load_dotenv
from flask import Flask, abort, g, request, session
from werkzeug.exceptions import HTTPException

import provider

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
FORMATS = json.loads((ROOT / "formats.json").read_text())
app = Flask(__name__, static_folder="../frontend", static_url_path="/static")
app.json.sort_keys = False
if not os.getenv("JWT_SECRET"):
    raise RuntimeError("Set JWT_SECRET in backend/.env")

app.config.update(SECRET_KEY=os.environ["JWT_SECRET"], SESSION_COOKIE_SAMESITE="Strict",
                  DATABASE=os.getenv("ECHO_DB", "users.db"), MAX_CONTENT_LENGTH=5_000_000,
                  LIMIT=int(os.getenv("ACCOUNT_LIMIT", "50")),
                  BUDGET=int(os.getenv("PROVIDER_LIMIT", "50")))


def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error):
    if "db" in g:
        g.db.close()


def init_db():
    with app.app_context():
        db().executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS campaigns(id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner INTEGER, title TEXT, data TEXT, version INTEGER, updated INTEGER);
        CREATE INDEX IF NOT EXISTS by_owner ON campaigns(owner,updated);
        CREATE TABLE IF NOT EXISTS usage(day INTEGER, owner INTEGER, calls INTEGER,
            PRIMARY KEY(day,owner));
        CREATE TABLE IF NOT EXISTS attempts(ip TEXT, minute INTEGER, count INTEGER,
            PRIMARY KEY(ip,minute));
        """)


init_db()


@app.errorhandler(HTTPException)
def error(exc):
    return {"error": exc.description}, exc.code


@app.before_request
def identify():
    if request.method != "GET" and not request.is_json:
        abort(415)
    if request.endpoint in (None, "index", "static", "health", "auth", "logout"):
        return
    token = request.headers.get("Authorization", "").removeprefix("Bearer ") or session.get("token")
    try:
        g.uid = jwt.decode(token or "", app.secret_key, algorithms=["HS256"],
                           options={"require": ["exp", "user_id"]})["user_id"]
    except jwt.InvalidTokenError:
        abort(401, "Sign in to continue.")
    if not db().execute("SELECT 1 FROM users WHERE id=?", (g.uid,)).fetchone():
        abort(401)


def body():
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400)
    return data


def field(data, name, limit, required=False):
    value = data.get(name, "")
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        abort(400, f"Check {name} (maximum {limit} characters).")
    return value


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/register")
@app.post("/login")
def auth():
    minute = int(time.time() // 60)
    with db() as con:
        con.execute("DELETE FROM attempts WHERE minute < ?", (minute,))
        key = (request.remote_addr, minute)
        con.execute("""INSERT INTO attempts VALUES(?,?,1) ON CONFLICT(ip,minute)
                       DO UPDATE SET count=count+1""", key)
        count = con.execute("SELECT count FROM attempts WHERE ip=? AND minute=?", key).fetchone()[0]
    if count > 20:
        abort(429, "Try again next minute.")
    data = body()
    name = field(data, "username", 100, True).strip()
    password = field(data, "password", 72, True).encode()
    if len(password) > 72:
        abort(400, "Use at most 72 password bytes.")
    if request.path == "/register":
        if len(name) < 3 or len(data["password"]) < 8:
            abort(400, "Use 3+ characters for username and 8+ for password.")
        try:
            with con:
                con.execute("INSERT INTO users(username,password) VALUES(?,?)",
                            (name, bcrypt.hashpw(password, bcrypt.gensalt())))
        except sqlite3.IntegrityError:
            abort(409, "Username taken.")
        return {"message": "Registered"}, 201
    user = con.execute("SELECT * FROM users WHERE username=?", (name,)).fetchone()
    if not user or not bcrypt.checkpw(password, user["password"]):
        abort(401, "Incorrect username or password.")
    session["token"] = jwt.encode({"user_id": user["id"], "exp": int(time.time()) + 86400},
                                  app.secret_key, algorithm="HS256")
    return {"token": session["token"]}


@app.post("/logout")
def logout():
    session.clear()
    return {}


def usage(reserve=False):
    today = int(time.time() // 86400)
    with db() as con:
        if reserve:
            con.execute("BEGIN IMMEDIATE")
        total, mine = con.execute("""SELECT coalesce(sum(calls),0),
            coalesce(sum(CASE WHEN owner=? THEN calls END),0) FROM usage WHERE day=?""",
            (g.uid, today)).fetchone()
        if reserve:
            if total >= app.config["BUDGET"] or mine >= app.config["LIMIT"]:
                return False
            con.execute("""INSERT INTO usage VALUES(?,?,1) ON CONFLICT(day,owner)
                           DO UPDATE SET calls=calls+1""", (today, g.uid))
            return True
        return dict(daily_usage=mine, daily_limit=app.config["LIMIT"],
                    shared_remaining=max(0, app.config["BUDGET"] - total))


@app.get("/verify")
@app.get("/api-status")
def status():
    name = db().execute("SELECT username FROM users WHERE id=?", (g.uid,)).fetchone()[0]
    return dict(usage(), username=name, formats=FORMATS, valid=True,
                configured=bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")))


def platforms(data):
    items = data.get("platforms", [])
    if (not isinstance(items, list) or len(items) > len(FORMATS)
            or any(p not in FORMATS for p in items) or len(set(items)) != len(items)):
        abort(400, "Choose valid, distinct formats.")
    return items


@app.post("/repurpose")
def repurpose():
    data = body()
    items = platforms(data)
    if not items:
        abort(400, "Choose a format.")
    brief = {k: field(data, k, 1500) for k in
             ("tone", "length", "audience", "goal", "voice", "avoid", "brief")}
    brief["source"] = field(data, "content", 30000, True)
    brief["selection"] = field(data, "selection", 30000)
    model, key = os.getenv("GEMINI_MODEL"), os.getenv("GEMINI_API_KEY")
    if not model or not key:
        abort(503, "Set GEMINI_MODEL and GEMINI_API_KEY in backend/.env and restart.")
    results = []
    for item in items:
        result = dict(platform=item, status="failed", content="", error=None)
        results.append(result)
        if not usage(True):
            result["error"] = "Daily budget reached. Resets at midnight UTC."
            continue
        prompt = brief.copy()
        if item.endswith("Content Suite"):
            prompt["components"] = [p for p in FORMATS if p.startswith(item.split()[0]) and p != item]
        try:
            output = provider.generate(model, key, prompt, item)
            result.update(status="ok", content=output, model=model, promptVersion=1)
        except requests.Timeout:
            result["error"] = "Generation timed out."
        except (requests.RequestException, ValueError, TypeError, KeyError, IndexError, AttributeError):
            result["error"] = "No usable output. Check model, quota and source."
    return {"results": results}


@app.get("/campaigns")
def campaigns():
    return {"items": [dict(row) for row in db().execute(
        "SELECT id,title,updated FROM campaigns WHERE owner=? ORDER BY updated DESC,id DESC",
        (g.uid,))]}


@app.post("/campaigns")
@app.route("/campaigns/<int:cid>", methods=["GET", "PUT", "DELETE"])
def campaign(cid=None):
    with db() as con:
        if cid is not None:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT * FROM campaigns WHERE id=? AND owner=?", (cid,g.uid)).fetchone()
            if not row:
                abort(404)
            if request.method == "GET":
                return dict(id=cid, version=row["version"], data=json.loads(row["data"]))
            if body().get("version") != row["version"]:
                abort(409, "Changed in another tab. Copy your edits before reloading.")
            if request.method == "DELETE":
                con.execute("DELETE FROM campaigns WHERE id=?", (cid,))
                return {}
        data = body().get("data")
        if not isinstance(data, dict):
            abort(400)
        platforms(data)
        title = field(data, "title", 120).strip() or "Untitled campaign"
        for k in ("tone", "length", "audience", "goal", "voice", "avoid", "brief"):
            field(data, k, 1500)
        field(data, "content", 30000)
        assets = data.get("assets")
        if not isinstance(assets, dict):
            abort(400)
        for name, asset in assets.items():
            if name not in FORMATS or not isinstance(asset, dict):
                abort(400)
            field(asset, "text", 30000)
            history = asset.get("history", [])
            if not isinstance(history, list) or any(not isinstance(v,str) for v in history):
                abort(400)
        values = (title, json.dumps(data, ensure_ascii=False), int(time.time()))
        if cid is None:
            cid = con.execute("""INSERT INTO campaigns(title,data,updated,owner,version)
                                 VALUES(?,?,?,?,1)""", (*values,g.uid)).lastrowid
            version = 1
        else:
            version = row["version"] + 1
            con.execute("UPDATE campaigns SET title=?,data=?,updated=?,version=? WHERE id=?",
                        (*values, version, cid))
        return dict(id=cid, version=version)


if __name__ == "__main__":
    app.run(port=5000)
