"""Навчальний каркас для лабораторної роботи №3.

Навмисно незавершені маршрути /login, /auth/callback і перевірка прав.
Мета роботи — реалізувати їх самостійно з використанням Authlib.
"""
from __future__ import annotations

import hmac
import os
import secrets
from datetime import timedelta

from authlib.integrations.base_client import OAuthError
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, redirect, request, session, url_for

from variants import VARIANTS

load_dotenv()
app = Flask(__name__)

# Задайте власний секрет у .env. Не використовуйте постійний секрет із прикладів.
if not os.getenv("FLASK_SECRET_KEY"):
    raise RuntimeError("Задайте FLASK_SECRET_KEY у локальному файлі .env (див. README).")
app.config.update(
    SECRET_KEY=os.environ["FLASK_SECRET_KEY"],
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Для локального http://localhost вимкнено. У production HTTPS => True.
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
)

oauth = OAuth(app)
client_id = os.getenv("GOOGLE_CLIENT_ID")
client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
if client_id and client_secret:
    oauth.register(
        name="google",
        client_id=client_id,
        client_secret=client_secret,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={
            "scope": "openid email profile",
            "code_challenge_method": "S256",
        },
    )


def current_user() -> dict | None:
    """Мінімальний профіль користувача у локальній сесії."""
    user = session.get("user")
    return user if isinstance(user, dict) and user.get("sub") else None


def role_for_sub(google_sub: str) -> str:
    """Локальні права, не Google-області доступу. Адміністратор визначається сервером."""
    editor_sub = os.getenv("LAB_EDITOR_SUB", "")
    return "editor" if editor_sub and google_sub == editor_sub else "viewer"


def _verify_csrf() -> bool:
    expected_token = session.get("csrf_token")
    received_token = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
    return (
        isinstance(expected_token, str)
        and isinstance(received_token, str)
        and hmac.compare_digest(expected_token, received_token)
    )


@app.get("/")
def index():
    return jsonify(
        message="Лабораторна №3: Google OIDC, автентифікація і авторизація",
        logged_in=bool(current_user()),
        variant=os.getenv("LAB_VARIANT", "1"),
        links=["/login", "/profile", "/resource"],
    )


@app.get("/login")
def login():
    if not (client_id and client_secret):
        return jsonify(error="Спочатку задайте GOOGLE_CLIENT_ID і GOOGLE_CLIENT_SECRET в .env"), 503
    redirect_uri = url_for("callback", _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@app.get("/auth/callback")
def callback():
    if not (client_id and client_secret):
        return jsonify(error="Спочатку задайте GOOGLE_CLIENT_ID і GOOGLE_CLIENT_SECRET в .env"), 503
    try:
        token = oauth.google.authorize_access_token()
    except OAuthError as exc:
        return jsonify(error=exc.error), 400

    userinfo = token.get("userinfo")
    if not userinfo or not userinfo.get("sub"):
        return jsonify(error="Не вдалося перевірити дані користувача"), 400

    session.clear()
    google_sub = userinfo["sub"]
    session["user"] = {
        "sub": google_sub,
        "name": userinfo.get("name", ""),
        "role": role_for_sub(google_sub),
    }
    session.permanent = True
    session["csrf_token"] = secrets.token_urlsafe(32)
    return redirect(url_for("profile"))


@app.get("/profile")
def profile():
    user = current_user()
    if not user:
        return jsonify(error="Потрібен вхід"), 401
    return jsonify(sub=user["sub"], name=user.get("name", ""), role=user.get("role", "viewer"))


def allowed_for_variant(user: dict, method: str, spec: dict) -> bool:
    return method == spec.get("method") and user.get("role") in spec.get("roles", [])


@app.route("/resource", methods=["GET", "POST"])
def resource():
    user = current_user()
    if not user:
        return jsonify(error="Потрібен вхід"), 401
    try:
        variant = int(os.getenv("LAB_VARIANT", "1"))
        spec = VARIANTS[variant]
    except (ValueError, KeyError):
        return jsonify(error="Невідомий LAB_VARIANT (1–24)"), 500

    if request.method != spec["method"]:
        return jsonify(error="Метод не передбачений у варіанті"), 405
    if not allowed_for_variant(user, request.method, spec):
        return jsonify(error="Недостатньо прав"), 403

    if request.method == "POST" and not _verify_csrf():
        return jsonify(error="Invalid CSRF token"), 403
    return jsonify(status="ok", resource=spec["resource"], action=spec["method"])


@app.post("/logout")
def logout():
    if not _verify_csrf():
        return jsonify(error="Invalid CSRF token"), 403
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
