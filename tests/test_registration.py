import pytest
from playwright.sync_api import APIRequestContext

from tests.pages.auth_api import AuthAPI
from tests.pages.test_data import (
    generate_full_name,
    generate_password,
    generate_phone,
)


def assert_validation_error(response, *text_parts: str) -> None:
    assert response.status == 400
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get("detail"), list)
    details = " ".join(str(item) for item in body["detail"])
    for text in text_parts:
        assert text in details


def test_register_valid_user_and_login(api_context: APIRequestContext) -> None:
    auth = AuthAPI(api_context)
    phone = generate_phone()
    password = generate_password()
    full_name = generate_full_name()

    response = auth.register(full_name, phone, password, password)

    assert response.status == 200
    body = response.json()
    assert body["message"] == "Registration successful. Please log in to continue."
    data = body["data"]
    assert isinstance(data["id"], str)
    assert data["id"].startswith("US_")
    assert data["full_name"] == full_name
    assert data["phone_number"] == phone
    assert "email" in data

    login = auth.login(phone, password)
    assert login.status == 200
    login_data = login.json()["data"]
    assert isinstance(login_data["access_token"], str)
    assert login_data["access_token"].strip()


def test_register_duplicate_phone(api_context: APIRequestContext) -> None:
    auth = AuthAPI(api_context)
    phone = generate_phone()
    password = generate_password()
    payload = (generate_full_name(), phone, password, password)

    assert auth.register(*payload).status == 200

    duplicate = auth.register(*payload)
    assert duplicate.status == 400
    assert duplicate.json() == {"detail": "Phone number already registered"}


@pytest.mark.parametrize("phone", ["981234567", "8712345678", "981234567a"])
def test_register_rejects_invalid_phone(
    api_context: APIRequestContext,
    phone: str,
) -> None:
    password = generate_password()
    response = AuthAPI(api_context).register(
        generate_full_name(), phone, password, password
    )
    assert_validation_error(response)


@pytest.mark.parametrize(
    ("password", "expected"),
    [
        ("Ab1", "at least 6 characters"),
        ("A" + "a" * 99 + "1", "at most 100 characters"),
        ("password1", "upper"),
        ("PASSWORD1", "lower"),
        ("Password", "number"),
    ],
)
def test_register_rejects_invalid_password(
    api_context: APIRequestContext,
    password: str,
    expected: str,
) -> None:
    response = AuthAPI(api_context).register(
        generate_full_name(), generate_phone(), password, password
    )
    assert_validation_error(response, expected)


@pytest.mark.parametrize("field", ["full_name", "phone_number", "password", "confirm_password"])
def test_register_rejects_empty_required_field(
    api_context: APIRequestContext,
    field: str,
) -> None:
    password = generate_password()
    payload = {
        "full_name": generate_full_name(),
        "phone_number": generate_phone(),
        "password": password,
        "confirm_password": password,
    }
    payload[field] = ""
    response = api_context.post("/api/v1/auth/register", data=payload)
    assert_validation_error(response)


@pytest.mark.parametrize("field", ["full_name", "phone_number", "password", "confirm_password"])
def test_register_rejects_missing_required_field(
    api_context: APIRequestContext,
    field: str,
) -> None:
    password = generate_password()
    payload = {
        "full_name": generate_full_name(),
        "phone_number": generate_phone(),
        "password": password,
        "confirm_password": password,
    }
    del payload[field]
    response = api_context.post("/api/v1/auth/register", data=payload)
    assert_validation_error(response, "Field required")


def test_register_rejects_mismatched_password_confirmation(
    api_context: APIRequestContext,
) -> None:
    password = generate_password()
    response = AuthAPI(api_context).register(
        generate_full_name(),
        generate_phone(),
        password,
        generate_password(),
    )
    assert_validation_error(response, "Passwords do not match")


@pytest.mark.parametrize(
    ("full_name", "expected"),
    [
        ("A", "at least 3 characters"),
        ("A" * 101, "at most 100 characters"),
        ("Test User123", "only letters and spaces"),
    ],
)
def test_register_rejects_invalid_full_name(
    api_context: APIRequestContext,
    full_name: str,
    expected: str,
) -> None:
    password = generate_password()
    response = AuthAPI(api_context).register(
        full_name, generate_phone(), password, password
    )
    assert_validation_error(response, expected)
