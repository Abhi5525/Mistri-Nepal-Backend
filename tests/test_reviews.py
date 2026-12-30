import secrets
import string
from datetime import datetime, timedelta, timezone

import pytest
from playwright.sync_api import APIRequestContext
from tests.pages.booking_api import BookingAPI
from tests.pages.review_api import ReviewAPI
from tests.pages.test_data import booking_payload


def generate_phone() -> str:
    suffix = "".join(str(secrets.randbelow(10)) for _ in range(8))
    return f"98{suffix}"


def generate_password() -> str:
    alphabet = string.ascii_letters + string.digits
    characters = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
    ]
    characters.extend(secrets.choice(alphabet) for _ in range(13))
    secrets.SystemRandom().shuffle(characters)
    return "".join(characters)


def register_and_login(api_context: APIRequestContext) -> dict[str, str]:
    phone = generate_phone()
    password = generate_password()
    name_suffix = "".join(
        secrets.choice(string.ascii_letters) for _ in range(8)
    )
    full_name = f"Mistri Test {name_suffix}"

    registration = api_context.post(
        "/api/v1/auth/register",
        data={
            "full_name": full_name,
            "phone_number": phone,
            "password": password,
            "confirm_password": password,
        },
    )
    assert registration.status == 200

    login = api_context.post(
        "/api/v1/auth/login",
        data={"phone_number": phone, "password": password},
    )
    assert login.status == 200
    login_data = login.json().get("data")
    assert isinstance(login_data, dict)
    token = login_data.get("access_token")
    assert isinstance(token, str)
    assert token.strip()

    return {
        "phone": phone,
        "password": password,
        "Authorization": f"Bearer {token}",
    }


def create_booking(api_context, headers, professional_profile_id) -> dict:
    response = BookingAPI(api_context).create(
        headers=headers,
        payload=booking_payload(professional_profile_id),
    )
    assert response.status == 200
    booking = response.json()
    assert isinstance(booking, dict)
    return booking


@pytest.fixture
def customer_headers(api_context: APIRequestContext) -> dict[str, str]:
    customer = register_and_login(api_context)
    return {"Authorization": customer["Authorization"]}


def test_submit_rating_creates_review(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    booking = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )

    response = ReviewAPI(api_context).submit_rating(
        booking_id=booking["booking_id"],
        rating=5,
        headers=customer_headers,
    )

    assert response.status == 200
    review = response.json()
    assert isinstance(review, dict)
    assert isinstance(review.get("review_id"), str)
    assert review["review_id"].startswith("RV_")
    assert review["booking_id"] == booking["booking_id"]
    assert isinstance(review.get("reviewer_id"), str)
    assert review["professional_profile_id"] == qa_professional_profile_id
    assert review["rating"] == 5
    assert review["review_text"] is None
    assert isinstance(review.get("created_at"), str)
    assert isinstance(review.get("updated_at"), str)


def test_submit_rating_updates_existing_review(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    booking = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )

    first = ReviewAPI(api_context).submit_rating(
        booking["booking_id"], 3, customer_headers
    )
    assert first.status == 200
    first_review = first.json()

    second = ReviewAPI(api_context).submit_rating(
        booking["booking_id"], 5, customer_headers
    )

    assert second.status == 200
    second_review = second.json()
    assert second_review["review_id"] == first_review["review_id"]
    assert second_review["rating"] == 5
    assert second_review["booking_id"] == booking["booking_id"]


def test_submit_review_text_separately(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    booking = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )

    rating_response = ReviewAPI(api_context).submit_rating(
        booking["booking_id"], 4, customer_headers
    )
    assert rating_response.status == 200
    first_review = rating_response.json()

    text_response = ReviewAPI(api_context).submit_text(
        booking["booking_id"], "Good and reliable service", customer_headers
    )

    assert text_response.status == 200
    review = text_response.json()
    assert review["review_id"] == first_review["review_id"]
    assert review["rating"] == 4
    assert review["review_text"] == "Good and reliable service"


@pytest.mark.parametrize("rating", [0, 6])
def test_rating_rejects_out_of_range_value(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
    rating: int,
) -> None:
    booking = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )
    response = api_context.post(
        f"/api/v1/reviews/{booking['booking_id']}/rate",
        headers=customer_headers,
        data={"rating": rating},
    )

    assert response.status == 400
    body = response.json()
    assert isinstance(body.get("detail"), list)


@pytest.mark.parametrize("review_text", ["", "A"])
def test_review_text_rejects_too_short_value(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
    review_text: str,
) -> None:
    booking = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )
    response = api_context.post(
        f"/api/v1/reviews/{booking['booking_id']}/text",
        headers=customer_headers,
        data={"review_text": review_text},
    )

    assert response.status == 400
    body = response.json()
    assert isinstance(body.get("detail"), list)


def test_review_rejects_unknown_booking(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
) -> None:
    response = api_context.post(
        "/api/v1/reviews/BK_DOES_NOT_EXIST/rate",
        headers=customer_headers,
        data={"rating": 5},
    )

    assert response.status == 404
    assert response.json()["detail"] == "Booking not found."


def test_review_rejects_booking_owned_by_another_user(
    api_context: APIRequestContext,
    qa_professional_profile_id: str,
) -> None:
    owner = register_and_login(api_context)
    owner_headers = {"Authorization": owner["Authorization"]}
    booking = create_booking(
        api_context,
        owner_headers,
        qa_professional_profile_id,
    )

    other = register_and_login(api_context)
    other_headers = {"Authorization": other["Authorization"]}
    response = api_context.post(
        f"/api/v1/reviews/{booking['booking_id']}/rate",
        headers=other_headers,
        data={"rating": 5},
    )

    assert response.status == 403
    assert response.json()["detail"] == "Not authorized to review this booking."


def test_review_routes_reject_missing_authentication(
    api_context: APIRequestContext,
) -> None:
    rate_response = api_context.post(
        "/api/v1/reviews/BK_DOES_NOT_EXIST/rate",
        data={"rating": 5},
    )
    text_response = api_context.post(
        "/api/v1/reviews/BK_DOES_NOT_EXIST/text",
        data={"review_text": "Test review"},
    )

    assert rate_response.status == 401
    assert text_response.status == 401


def test_get_professional_reviews(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    booking = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )
    submit = api_context.post(
        f"/api/v1/reviews/{booking['booking_id']}/rate",
        headers=customer_headers,
        data={"rating": 4},
    )
    assert submit.status == 200

    response = ReviewAPI(api_context).list_for_professional(
        professional_profile_id=qa_professional_profile_id,
    )

    assert response.status == 200
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get("data"), list)

    pagination = body.get("paginationMeta")
    assert isinstance(pagination, dict)
    assert isinstance(pagination.get("totalRecords"), int)
    assert pagination["totalRecords"] >= 1
    assert any(
        review["booking_id"] == booking["booking_id"]
        for review in body["data"]
    )
