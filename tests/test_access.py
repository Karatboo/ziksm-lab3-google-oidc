"""Офлайн-тести без звернень до Google. Ніяких тестових login-маршрутів у застосунку.

Прапорці запуску:
  RUN_ACCEPTANCE=1  — після TODO 7 (перевірка ролей за LAB_VARIANT);
  RUN_CSRF=1        — після TODO 8–9 (CSRF для POST /resource і POST /logout).

Формат CSRF-токена, який очікують тести: session["csrf_token"] має збігатися із
заголовком X-CSRF-Token (або полем форми csrf_token). Якщо ви обрали інше рішення,
адаптуйте константи та допоміжні функції нижче й поясніть вибір у звіті.
"""
import os

import pytest

os.environ.setdefault("FLASK_SECRET_KEY", "local-tests-only-secret-not-for-production")

from app import app  # noqa: E402
from variants import VARIANTS  # noqa: E402

CSRF_TOKEN = "test-csrf-token"
CSRF_HEADERS = {"X-CSRF-Token": CSRF_TOKEN}


def make_client():
    app.config["TESTING"] = True
    return app.test_client()


def login_as(client, role, sub="test-user"):
    """Штучна сесія лише в тестовому клієнті Flask (без Google)."""
    with client.session_transaction() as s:
        s["user"] = {"sub": sub, "role": role, "name": "Test"}
        s["csrf_token"] = CSRF_TOKEN


def require(*flags):
    for flag in flags:
        if os.getenv(flag) != "1":
            pytest.skip(f"Увімкніть після виконання відповідних TODO: {flag}=1 python -m pytest")


# ---------- Завжди увімкнені перевірки ----------

def test_public_home():
    assert make_client().get("/").status_code == 200


def test_protected_profile_unauthenticated():
    assert make_client().get("/profile").status_code == 401


def test_resource_unauthenticated():
    assert make_client().get("/resource").status_code == 401


def test_logout_clears_session():
    """Працює і до, і після реалізації CSRF: токен передається коректно."""
    client = make_client()
    login_as(client, "viewer")
    client.post("/logout", headers=CSRF_HEADERS)
    assert client.get("/profile").status_code == 401


def test_variants_table_matches_methodical_guide():
    assert sorted(VARIANTS) == list(range(1, 25))
    for number, spec in VARIANTS.items():
        assert spec["method"] == ("GET" if number % 2 else "POST")
    # Усі POST-варіанти — лише editor; GET-варіанти — viewer і editor,
    # окрім варіанта 7 (облікові записи), де читати може лише editor.
    for number, spec in VARIANTS.items():
        if number % 2 == 0 or number == 7:
            assert spec["roles"] == ["editor"], number
        else:
            assert spec["roles"] == ["viewer", "editor"], number
    assert VARIANTS[13]["resource"] == "Список пристроїв"
    assert VARIANTS[17]["resource"] == "База активів"
    assert VARIANTS[23]["resource"] == "Ключові показники"


# ---------- Після TODO 7 (RUN_ACCEPTANCE=1) ----------

def test_allowed_role_after_implementation(monkeypatch):
    require("RUN_ACCEPTANCE")
    monkeypatch.setenv("LAB_VARIANT", "1")
    client = make_client()
    login_as(client, "viewer")
    assert client.get("/resource").status_code == 200


def test_denied_role_after_implementation(monkeypatch):
    """Варіант №2 дозволяє POST лише editor."""
    require("RUN_ACCEPTANCE")
    monkeypatch.setenv("LAB_VARIANT", "2")
    client = make_client()
    login_as(client, "viewer")
    # Токен коректний, тому відмова має бути саме через роль (403).
    assert client.post("/resource", headers=CSRF_HEADERS).status_code == 403


def test_variant_7_get_is_editor_only(monkeypatch):
    require("RUN_ACCEPTANCE")
    monkeypatch.setenv("LAB_VARIANT", "7")
    viewer = make_client()
    login_as(viewer, "viewer")
    assert viewer.get("/resource").status_code == 403
    editor = make_client()
    login_as(editor, "editor")
    assert editor.get("/resource").status_code == 200


def test_wrong_method_returns_405(monkeypatch):
    require("RUN_ACCEPTANCE")
    monkeypatch.setenv("LAB_VARIANT", "1")  # дозволений лише GET
    client = make_client()
    login_as(client, "editor")
    assert client.post("/resource", headers=CSRF_HEADERS).status_code == 405


def test_editor_post_with_csrf_token(monkeypatch):
    require("RUN_ACCEPTANCE")
    monkeypatch.setenv("LAB_VARIANT", "2")
    client = make_client()
    login_as(client, "editor")
    assert client.post("/resource", headers=CSRF_HEADERS).status_code == 200


# ---------- Після TODO 8–9 (RUN_CSRF=1) ----------

def test_editor_post_without_csrf_token_rejected(monkeypatch):
    require("RUN_ACCEPTANCE", "RUN_CSRF")
    monkeypatch.setenv("LAB_VARIANT", "2")
    client = make_client()
    login_as(client, "editor")
    assert client.post("/resource").status_code in (400, 403)


def test_editor_post_with_wrong_csrf_token_rejected(monkeypatch):
    require("RUN_ACCEPTANCE", "RUN_CSRF")
    monkeypatch.setenv("LAB_VARIANT", "2")
    client = make_client()
    login_as(client, "editor")
    response = client.post("/resource", headers={"X-CSRF-Token": "wrong"})
    assert response.status_code in (400, 403)


def test_logout_without_csrf_token_rejected():
    require("RUN_CSRF")
    client = make_client()
    login_as(client, "viewer")
    assert client.post("/logout").status_code in (400, 403)
    assert client.get("/profile").status_code == 200  # сесія збереглась
