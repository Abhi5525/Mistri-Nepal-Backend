import os
import secrets
import string

import pytest
from dotenv import load_dotenv
from playwright.sync_api import APIRequestContext, sync_playwright
from tests.pages.auth_api import AuthAPI

load_dotenv()


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.getenv("MISTRINEPAL_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


@pytest.fixture(scope="session")
def qa_credentials() -> dict[str, str]:
    phone = os.getenv("MISTRINEPAL_QA_PHONE")
    password = os.getenv("MISTRINEPAL_QA_PASSWORD")

    missing = [
        name
        for name, value in (
            ("MISTRINEPAL_QA_PHONE", phone),
            ("MISTRINEPAL_QA_PASSWORD", password),
        )
        if not value
    ]
    if missing:
        pytest.fail("Missing required environment variable(s): " + ", ".join(missing))

    return {"phone_number": phone, "password": password}


@pytest.fixture(scope="session")
def qa_district() -> str:
    return os.getenv("MISTRINEPAL_QA_DISTRICT", "Kathmandu")


@pytest.fixture(scope="session")
def qa_professional_profile_id() -> str:
    profile_id = os.getenv("MISTRINEPAL_QA_PROFESSIONAL_PROFILE_ID")
    if not profile_id:
        pytest.fail(
            "Missing required environment variable: "
            "MISTRINEPAL_QA_PROFESSIONAL_PROFILE_ID"
        )
    return profile_id


@pytest.fixture(scope="session")
def api_context(base_url: str) -> APIRequestContext:
    with sync_playwright() as playwright:
        context = playwright.request.new_context(base_url=base_url)
        yield context
        context.dispose()


def generate_phone() -> str:
    suffix = "".join(str(secrets.randbelow(10)) for _ in range(8))
    return f"98{suffix}"


def generate_password(length: int = 16) -> str:
    characters = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
    ]
    alphabet = string.ascii_letters + string.digits
    characters.extend(
        secrets.choice(alphabet) for _ in range(length - len(characters))
    )
    secrets.SystemRandom().shuffle(characters)
    return "".join(characters)


def generate_full_name(prefix: str = "Mistri Test") -> str:
    suffix = "".join(
        secrets.choice(string.ascii_letters) for _ in range(8)
    )
    return f"{prefix} {suffix}"


@pytest.fixture
def registered_customer(api_context: APIRequestContext) -> dict[str, str]:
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


@pytest.fixture
def customer_headers(
    api_context: APIRequestContext,
    registered_customer: dict[str, str],
) -> dict[str, str]:
    login = AuthAPI(api_context).login(
        phone=registered_customer["phone"],
        password=registered_customer["password"],
    )
    assert login.status == 200
    data = login.json().get("data")
    assert isinstance(data, dict)
    token = data.get("access_token")
    assert isinstance(token, str)
    assert token.strip()
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="session")
def access_token(
    api_context: APIRequestContext,
    qa_credentials: dict[str, str],
) -> str:
    response = api_context.post(
        "/api/v1/auth/login",
        data=qa_credentials,
    )
    if response.status != 200:
        pytest.fail(
            f"QA login failed with HTTP {response.status}; "
            "check the API and QA credentials."
        )

    body = response.json()
    token = body.get("data", {}).get("access_token")
    if not isinstance(token, str) or not token.strip():
        pytest.fail("QA login response did not contain a non-empty access token.")
    return token


@pytest.fixture(scope="session")
def authenticated_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}