# Лабораторна робота №3 — Google OAuth 2.0 / OpenID Connect

Навчальний каркас, **не готовий застосунок**. Маршрути `/login`, `/auth/callback` і `allowed_for_variant` навмисно містять `TODO`. Їх має реалізувати студент. Не публікуйте застосунок в Інтернеті.

## Підготовка

1. Python 3.11+; створіть середовище `python -m venv .venv`.
2. Windows: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
3. macOS/Linux: `./.venv/bin/python -m pip install -r requirements.txt`.
4. Скопіюйте `.env.example` у `.env`. Згенеруйте ключ командою:
   `python -c "import secrets; print(secrets.token_hex(32))"`
   Вставте результат у `FLASK_SECRET_KEY`. Не додавайте `.env` до звіту/Git.
5. Створіть OAuth client типу **Web application** у Google Auth Platform.
   Зареєструйте **точно** `http://localhost:5000/auth/callback` в Authorized redirect URIs.
   Налаштуйте екран згоди та тестових користувачів, якщо це потрібно.
6. Задайте `GOOGLE_CLIENT_ID` та `GOOGLE_CLIENT_SECRET` у `.env`.
7. Windows: `.\.venv\Scripts\python.exe app.py`; Linux/macOS: `./.venv/bin/python app.py`.
8. Перевірте `http://127.0.0.1:5000/` або `http://localhost:5000/`. Для логіну використовуйте саме `http://localhost:5000/` (не `127.0.0.1`): redirect URI формується з адреси запиту й має збігатися із зареєстрованим.

**Примітка:** якщо використовується інший порт або 127.0.0.1 замість localhost, їх треба точно внести й до консолі Google, і до callback. Для локального HTTP вимкнено Secure-cookie; у HTTPS-розгортанні необхідно ввімкнути `SESSION_COOKIE_SECURE=True` та налаштувати захист CSRF для POST-дій. Flask cookie — підписана, але не зашифрована: жодних OAuth-токенів у ній.

## Мета реалізації

- `TODO 1–2`: початок входу через Authlib `authorize_redirect`.
- `TODO 3–6`: обмін коду, перевірений `token["userinfo"]`, створення локальної сесії (`sub`, `name`, `role`; `session.permanent = True`; окремо `csrf_token`), без зберігання токенів; помилки Authlib (`OAuthError`) → HTTP 400.
- `TODO 7`: серверний доступ до `/resource` відповідно до `LAB_VARIANT` і `VARIANTS`.
- `TODO 8–9`: захист POST та локальний вихід; поясніть, чому logout не виходить з акаунта Google.

Офлайн-автотести (інтерпретатором із `.venv`; у Windows — `.\.venv\Scripts\python.exe`):

- `./.venv/bin/python -m pytest -q` — базові перевірки;
- після TODO 7: `RUN_ACCEPTANCE=1 ./.venv/bin/python -m pytest -q`;
- після TODO 8–9: `RUN_ACCEPTANCE=1 RUN_CSRF=1 ./.venv/bin/python -m pytest -q`.

У Windows PowerShell змінні задають так: `$env:RUN_ACCEPTANCE='1'; $env:RUN_CSRF='1'; .\.venv\Scripts\python.exe -m pytest -q`. Перевірки RBAC моделюють сесію **лише у тестовому клієнті Flask**, без тестових вебмаршрутів у застосунку.

## Формат CSRF-токена для тестів

Flask не має вбудованого CSRF-захисту. Тести очікують: під час входу (TODO 5) у сесії зберігається окремий ключ `session["csrf_token"]` (наприклад, `secrets.token_urlsafe(32)`), а для `POST /resource` і `POST /logout` сервер порівнює його через `hmac.compare_digest` із заголовком `X-CSRF-Token` (або полем форми `csrf_token`). Відсутній або хибний токен — HTTP 400 чи 403. Якщо обираєте інше рішення (наприклад, Flask-WTF), адаптуйте константи у `tests/test_access.py` і поясніть вибір у звіті. `SameSite=Lax` не замінює цієї перевірки.

**Обережно:** індивідуальні варіанти з методом POST тестуйте через `pytest` або невелику форму з CSRF-токеном. Простий браузерний GET не перевіряє POST. `LAB_EDITOR_SUB`: спочатку залишіть порожнім, увійдіть один раз, прочитайте власний `sub` у відповіді `/profile`, впишіть його в `.env` і перезапустіть застосунок. Не призначайте `editor` за email чи параметром запиту, а `sub` у звіті приховуйте.

## Джерела

- Google: https://developers.google.com/identity/protocols/oauth2/web-server
- OIDC: https://developers.google.com/identity/openid-connect/openid-connect
- Authlib: https://docs.authlib.org/en/latest/oauth2/client/web/flask.html
