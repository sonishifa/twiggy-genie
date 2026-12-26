import pytest
from sqlalchemy import select

from twiggy.core.accounts import issue_token
from twiggy.core.cities import CITY_CENTRES
from twiggy.models import Token, TokenKind, User

PASSWORD = "correct horse battery"
SIGNUP = {"name": "Asha", "email": "Asha@example.com", "password": PASSWORD}
PROFILE = {
    "name": "Asha",
    "address": "4 Hill Road",
    "city": "mumbai",
    "diet": "veg",
    "allergens": ["Peanuts"],
    "budget": 400,
}


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def session_token(client):
    response = client.post("/api/auth/signup", json=SIGNUP)
    assert response.status_code == 201
    return response.json()["token"]


def test_health_check(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_uptime_monitors_can_check_health_without_a_body(client):
    assert client.head("/healthz").status_code == 200


def test_signup_asks_only_for_a_name(client, session_token):
    profile = client.get("/api/profile", headers=bearer(session_token)).json()
    assert (profile["name"], profile["budget"], profile["allergens"]) == ("Asha", None, [])
    assert profile["address"] is profile["city"] is profile["diet"] is None


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/api/cart", None),
        ("GET", "/api/suggestions", None),
        ("POST", "/api/cart/items", {"dish_id": "D0001"}),
        ("POST", "/api/orders/preview", {}),
        ("POST", "/api/chat", {"message": "a dosa"}),
    ],
)
def test_nothing_can_be_ordered_before_the_diet_and_location_are_known(
    client, session_token, method, path, body
):
    response = client.request(method, path, json=body, headers=bearer(session_token))
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROFILE_INCOMPLETE"


def test_a_new_user_can_still_open_their_orders(client, session_token):
    assert client.get("/api/orders", headers=bearer(session_token)).json() == []


def test_a_saved_profile_is_normalised_and_unlocks_ordering(client, session_token):
    headers = bearer(session_token)
    assert client.put("/api/profile", json=PROFILE, headers=headers).is_success
    profile = client.get("/api/profile", headers=headers).json()
    assert (profile["city"], profile["allergens"]) == ("Mumbai", ["peanut"])
    assert (profile["lat"], profile["lng"]) == (19.0590, 72.8782)
    assert client.get("/api/cart", headers=headers).is_success


def test_login_ignores_email_case(client, session_token):
    credentials = {"email": "asha@EXAMPLE.com", "password": PASSWORD}
    response = client.post("/api/auth/login", json=credentials)
    assert response.status_code == 200
    assert client.get("/api/profile", headers=bearer(response.json()["token"])).is_success


def test_duplicate_email_is_rejected(client, session_token):
    response = client.post("/api/auth/signup", json=SIGNUP)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_TAKEN"


def test_login_does_not_reveal_which_emails_exist(client, session_token):
    wrong_password = client.post(
        "/api/auth/login", json={"email": SIGNUP["email"], "password": "wrong password"}
    )
    unknown_email = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}
    )
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_database_never_holds_raw_secrets(client, db, session_token):
    assert PASSWORD not in db.scalar(select(User.password_hash).where(User.email.is_not(None)))
    assert session_token not in db.scalars(select(Token.token_hash)).all()


def test_profile_update(client, session_token):
    client.put("/api/profile", json=PROFILE, headers=bearer(session_token))
    changed = PROFILE | {"diet": "jain", "city": "Pune"}
    client.put("/api/profile", json=changed, headers=bearer(session_token))
    saved = client.get("/api/profile", headers=bearer(session_token)).json()
    assert (saved["diet"], saved["city"], saved["lat"]) == ("jain", "Pune", 18.5116)


def test_coordinates_must_be_in_the_chosen_city(client, session_token):
    profile = PROFILE | {"lat": 12.97, "lng": 77.59}
    response = client.put("/api/profile", json=profile, headers=bearer(session_token))
    assert response.status_code == 422


def test_logout_revokes_the_token(client, session_token):
    assert client.post("/api/auth/logout", headers=bearer(session_token)).status_code == 204
    assert client.get("/api/profile", headers=bearer(session_token)).status_code == 401


@pytest.mark.parametrize("headers", [{}, bearer("made-up"), {"Authorization": "Basic abc"}])
def test_requests_without_a_valid_token_are_refused(client, headers):
    assert client.get("/api/profile", headers=headers).status_code == 401


def test_expired_token_is_refused(client, db, make_user, clock):
    token = issue_token(db, make_user().id, TokenKind.SESSION)
    clock.advance(days=7, seconds=1)
    assert client.get("/api/profile", headers=bearer(token)).status_code == 401


def test_stream_token_cannot_read_the_profile(client, session_token):
    stream = client.post("/api/tokens/stream", headers=bearer(session_token)).json()["token"]
    assert client.get("/api/profile", headers=bearer(stream)).status_code == 401


def test_a_new_mcp_token_replaces_the_old_one(client, db, session_token):
    for _ in range(2):
        assert client.post("/api/tokens/mcp", headers=bearer(session_token)).status_code == 201
    mcp_tokens = select(Token).where(Token.kind == TokenKind.MCP)
    assert len(db.scalars(mcp_tokens).all()) == 1

    client.delete("/api/tokens/mcp", headers=bearer(session_token))
    assert db.scalars(mcp_tokens).all() == []


def test_the_profile_page_can_tell_whether_an_mcp_token_exists(client, session_token):
    def is_active():
        return client.get("/api/tokens/mcp", headers=bearer(session_token)).json()["active"]

    assert not is_active()
    client.post("/api/tokens/mcp", headers=bearer(session_token))
    assert is_active()
    client.delete("/api/tokens/mcp", headers=bearer(session_token))
    assert not is_active()


def test_the_schema_lists_the_cities(client):
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    assert schemas["ProfileData"]["properties"]["city"]["enum"] == list(CITY_CENTRES)


def test_eval_token_matches_the_brief(client):
    body = {"diet": "veg", "allergens": ["peanut"], "city": "Pune", "budget": 500}
    first = client.post("/api/eval/token", json=body)
    second = client.post("/api/eval/token", json=body)
    assert first.status_code == 200
    assert list(first.json()) == ["token"]
    assert first.json() != second.json()

    profile = client.get("/api/profile", headers=bearer(first.json()["token"])).json()
    assert body.items() <= profile.items()


def test_eval_token_defaults(client):
    token = client.post("/api/eval/token", json={"diet": "jain"}).json()["token"]
    profile = client.get("/api/profile", headers=bearer(token)).json()
    assert (profile["allergens"], profile["city"], profile["budget"]) == ([], "Bengaluru", None)


@pytest.mark.parametrize(
    "body", [{}, {"diet": "vegan"}, {"diet": "veg", "city": "Jaipur"}, {"diet": "veg", "budget": 0}]
)
def test_eval_token_rejects_invalid_profiles(client, body):
    assert client.post("/api/eval/token", json=body).status_code == 422


def test_login_attempts_are_limited_per_email(client, clock):
    def attempt(email):
        body = {"email": email, "password": "wrong password"}
        return client.post("/api/auth/login", json=body).status_code

    assert [attempt("a@example.com") for _ in range(11)] == [401] * 10 + [429]
    assert attempt("b@example.com") == 401
    clock.advance(minutes=1)
    assert attempt("a@example.com") == 401
