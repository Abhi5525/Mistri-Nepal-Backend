import secrets
import string

import pytest
from playwright.sync_api import APIRequestContext
from tests.pages.auth_api import AuthAPI
from tests.pages.test_data import generate_email, generate_full_name, generate_password, generate_phone
from tests.pages.user_api import UserAPI


def register_user(api_context: APIRequestContext) -> dict[str, str]:
    phone = generate_phone()
    password = generate_password()
    full_name = generate_full_name()

    response = AuthAPI(api_context).register(
        full_name=full_name,
        phone=phone,
        password=password,
        confirm_password=password,
    )
    assert response.status == 200
    return {
        "phone": phone,
        "password": password,
        "full_name": full_name,
    }


def login_user(
    api_context: APIRequestContext,
    phone: str,
    password: str,
) -> dict:
    response = AuthAPI(api_context).login(phone=phone, password=password)
    assert response.status == 200
    body = response.json()
    assert isinstance(body.get("data"), dict)
    return body["data"]


def auth_headers(login_data: dict) -> dict[str, str]:
    token = login_data.get("access_token")
    assert isinstance(token, str)
    assert token.strip()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def registered_user(api_context: APIRequestContext) -> dict[str, str]:
    return register_user(api_context)


@pytest.fixture
def customer_session(
    api_context: APIRequestContext,
    registered_user: dict[str, str],
) -> tuple[dict[str, str], dict[str, str]]:
    login_data = login_user(
        api_context,
        registered_user["phone"],
        registered_user["password"],
    )
    return registered_user, auth_headers(login_data)


def test_current_user_profile(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    registered_user, headers = customer_session
    response = UserAPI(api_context).get_profile(headers)

    assert response.status == 200
    profile = response.json()
    assert isinstance(profile, dict)
    assert profile["full_name"] == registered_user["full_name"]
    assert profile["phone_number"] == registered_user["phone"]
    assert isinstance(profile["id"], str)
    assert isinstance(profile["is_active"], bool)
    assert "email" in profile
    assert "fcm_token" in profile
    assert "created_at" in profile


def test_update_current_user_profile(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    registered_user, headers = customer_session
    name_suffix = "".join(
        secrets.choice(string.ascii_letters) for _ in range(8)
    )
    new_full_name = f"Mistri Updated {name_suffix}"
    new_email = generate_email()

    response = UserAPI(api_context).update_profile(
        headers=headers,
        data={"full_name": new_full_name, "email": new_email},
    )

    assert response.status == 200
    profile = response.json()
    assert profile["full_name"] == new_full_name
    assert profile["email"] == new_email
    assert profile["phone_number"] == registered_user["phone"]

    profile_response = api_context.get("/api/v1/users/me", headers=headers)
    assert profile_response.status == 200
    assert profile_response.json()["email"] == new_email


@pytest.mark.parametrize(
    ("payload", "expected_text"),
    [
        ({"full_name": "A"}, "at least 3 characters"),
        ({"full_name": "A" * 101}, "at most 100 characters"),
        ({"full_name": "Invalid Name123"}, "only letters and spaces"),
        ({"email": "invalid-email"}, "Invalid email format"),
    ],
)
def test_update_profile_rejects_invalid_fields(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
    payload: dict,
    expected_text: str,
) -> None:
    _, headers = customer_session
    response = api_context.put(
        "/api/v1/users/me",
        headers=headers,
        data=payload,
    )

    assert response.status == 400
    body = response.json()
    assert isinstance(body.get("detail"), list)
    assert expected_text in " ".join(str(detail) for detail in body["detail"])


def test_update_profile_rejects_duplicate_email(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    _, headers = customer_session
    email = generate_email()

    first_update = api_context.put(
        "/api/v1/users/me",
        headers=headers,
        data={"email": email},
    )
    assert first_update.status == 200

    second_user = register_user(api_context)
    second_login = login_user(
        api_context,
        second_user["phone"],
        second_user["password"],
    )
    second_headers = auth_headers(second_login)

    duplicate_response = api_context.put(
        "/api/v1/users/me",
        headers=second_headers,
        data={"email": email},
    )
    assert duplicate_response.status == 400
    assert duplicate_response.json()["detail"] == "Email already in use"


def test_change_password(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    registered_user, headers = customer_session
    new_password = generate_password()

    response = api_context.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        data={
            "old_password": registered_user["password"],
            "new_password": new_password,
            "confirm_new_password": new_password,
        },
    )

    assert response.status == 200
    assert response.json() == {"message": "Password changed successfully"}

    old_login = api_context.post(
        "/api/v1/auth/login",
        data={
            "phone_number": registered_user["phone"],
            "password": registered_user["password"],
        },
    )
    assert old_login.status == 401

    new_login = api_context.post(
        "/api/v1/auth/login",
        data={
            "phone_number": registered_user["phone"],
            "password": new_password,
        },
    )
    assert new_login.status == 200


def test_change_password_rejects_incorrect_old_password(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    _, headers = customer_session
    new_password = generate_password()
    response = api_context.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        data={
            "old_password": generate_password(),
            "new_password": new_password,
            "confirm_new_password": new_password,
        },
    )

    assert response.status == 400
    assert response.json()["detail"] == "Incorrect old password"


@pytest.mark.parametrize(
    ("payload", "expected_status"),
    [
        (
            {
                "old_password": "GENERATED_BY_TEST",
                "new_password": "Ab1",
                "confirm_new_password": "Ab1",
            },
            400,
        ),
        (
            {
                "old_password": "GENERATED_BY_TEST",
                "new_password": "ValidPass123",
                "confirm_new_password": "DifferentPass123",
            },
            400,
        ),
    ],
)
def test_change_password_validation(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
    payload: dict,
    expected_status: int,
) -> None:
    registered_user, headers = customer_session
    payload = dict(payload)
    payload["old_password"] = registered_user["password"]

    response = api_context.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        data=payload,
    )
    assert response.status == expected_status
    assert isinstance(response.json().get("detail"), list)


def test_update_fcm_token(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    _, headers = customer_session
    token = f"mistri-test-fcm-{secrets.token_hex(12)}"
    response = api_context.post(
        "/api/v1/users/me/fcm-token",
        headers=headers,
        data={"fcm_token": token},
    )

    assert response.status == 200
    assert response.json() == {"message": "FCM token updated successfully"}

    profile_response = api_context.get("/api/v1/users/me", headers=headers)
    assert profile_response.status == 200
    assert profile_response.json()["fcm_token"] == token


def test_update_fcm_token_rejects_short_token(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    _, headers = customer_session
    response = api_context.post(
        "/api/v1/users/me/fcm-token",
        headers=headers,
        data={"fcm_token": "short"},
    )

    assert response.status == 400
    body = response.json()
    assert isinstance(body.get("detail"), list)


def test_customer_cannot_access_admin_routes(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    _, headers = customer_session

    for path in (
        "/api/v1/users/search",
        "/api/v1/users/admin/all",
    ):
        response = api_context.get(path, headers=headers)
        assert response.status == 403

    profile_response = api_context.get(
        "/api/v1/users/not-a-real-user",
        headers=headers,
    )
    assert profile_response.status == 403


def test_soft_delete_current_user_account(
    api_context: APIRequestContext,
    customer_session: tuple[dict[str, str], dict[str, str]],
) -> None:
    registered_user, headers = customer_session
    response = api_context.delete(
        "/api/v1/users/me",
        headers=headers,
        data={"password": registered_user["password"]},
    )

    assert response.status == 200
    assert response.json() == {"message": "Account deleted successfully"}

    login_response = api_context.post(
        "/api/v1/auth/login",
        data={
            "phone_number": registered_user["phone"],
            "password": registered_user["password"],
        },
    )
    assert login_response.status == 403
