import secrets
import string
from datetime import datetime, timedelta, timezone

import pytest
from playwright.sync_api import APIRequestContext
from tests.pages.booking_api import BookingAPI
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


def register_customer(api_context: APIRequestContext) -> dict[str, str]:
    phone = generate_phone()
    password = generate_password()
    name_suffix = "".join(
        secrets.choice(string.ascii_letters) for _ in range(8)
    )
    full_name = f"Mistri Test {name_suffix}"

    response = api_context.post(
        "/api/v1/auth/register",
        data={
            "full_name": full_name,
            "phone_number": phone,
            "password": password,
            "confirm_password": password,
        },
    )
    assert response.status == 200
    return {
        "phone": phone,
        "password": password,
    }


def login_customer(
    api_context: APIRequestContext,
    credentials: dict[str, str],
) -> dict[str, str]:
    response = api_context.post(
        "/api/v1/auth/login",
        data={
            "phone_number": credentials["phone"],
            "password": credentials["password"],
        },
    )
    assert response.status == 200
    data = response.json().get("data")
    assert isinstance(data, dict)
    token = data.get("access_token")
    assert isinstance(token, str)
    assert token.strip()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def customer_headers(api_context: APIRequestContext) -> dict[str, str]:
    credentials = register_customer(api_context)
    return login_customer(api_context, credentials)


def create_booking(
    api_context: APIRequestContext,
    headers: dict[str, str],
    professional_profile_id: str,
) -> dict:
    response = BookingAPI(api_context).create(
        headers=headers,
        payload=booking_payload(professional_profile_id),
    )
    assert response.status == 200
    body = response.json()
    assert isinstance(body, dict)
    return body


def test_create_booking(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    response = BookingAPI(api_context).create(
        headers=customer_headers,
        payload=booking_payload(qa_professional_profile_id),
    )

    assert response.status == 200
    booking = response.json()
    assert isinstance(booking, dict)
    assert isinstance(booking.get("booking_id"), str)
    assert booking["booking_id"].startswith("BK_")
    assert isinstance(booking.get("booked_by_id"), str)
    assert booking["professional_profile_id"] == qa_professional_profile_id
    assert isinstance(booking.get("booking_start_time"), str)
    assert isinstance(booking.get("booking_end_time"), str)
    assert isinstance(booking.get("booked_at"), str)
    assert booking["status"] == "Pending Payment"
    assert booking["payment_status"] == "Unpaid"
    assert isinstance(booking["total_fee"], (int, float))
    assert isinstance(booking["advance_fee"], (int, float))
    assert isinstance(booking["paid_amount"], (int, float))
    assert isinstance(booking["due_amount"], (int, float))
    assert booking["paid_amount"] == 0
    assert booking["due_amount"] == booking["total_fee"]
    assert booking["booked_location"] == {
        "latitude": 27.7172,
        "longitude": 85.3240,
    }
    assert booking["service_receiver"] is None
    assert booking["is_for_self"] is True


def test_create_booking_for_service_receiver(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    payload = booking_payload(qa_professional_profile_id)
    payload["is_for_self"] = False
    payload["service_receiver"] = {
        "name": "Sita Ram",
        "address": "Baluwatar, Kathmandu",
        "relationship": "Mother",
    }

    response = BookingAPI(api_context).create(
        headers=customer_headers,
        payload=payload,
    )

    assert response.status == 200
    booking = response.json()
    assert booking["is_for_self"] is False
    assert booking["service_receiver"] == {
        "name": "Sita Ram",
        "address": "Baluwatar, Kathmandu",
        "relationship": "Mother",
    }


@pytest.mark.parametrize(
    ("is_for_self", "service_receiver", "expected_detail"),
    [
        (
            True,
            {"name": "Sita Ram", "address": "Baluwatar", "relationship": "Mother"},
            "must not be provided when the booking is for yourself",
        ),
        (False, None, "required when the booking is for someone else"),
    ],
)
def test_create_booking_rejects_service_receiver_inconsistency(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
    is_for_self: bool,
    service_receiver: dict | None,
    expected_detail: str,
) -> None:
    payload = booking_payload(qa_professional_profile_id)
    payload["is_for_self"] = is_for_self
    if service_receiver is not None:
        payload["service_receiver"] = service_receiver

    response = BookingAPI(api_context).create(
        headers=customer_headers,
        payload=payload,
    )

    assert response.status == 400
    assert expected_detail in response.json()["detail"]


def test_list_current_user_bookings(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    created = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )

    response = api_context.get(
        "/api/v1/booking/me",
        headers=customer_headers,
        params={"page": 1, "size": 10},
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
        booking["booking_id"] == created["booking_id"]
        for booking in body["data"]
    )


def test_get_created_booking(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
) -> None:
    created = create_booking(
        api_context,
        customer_headers,
        qa_professional_profile_id,
    )
    response = api_context.get(
        f"/api/v1/booking/{created['booking_id']}",
        headers=customer_headers,
    )

    assert response.status == 200
    booking = response.json()
    assert booking["booking_id"] == created["booking_id"]
    assert booking["professional_profile_id"] == qa_professional_profile_id
    assert booking["status"] == "Pending Payment"
    assert booking["payment_status"] == "Unpaid"


def test_create_booking_rejects_unknown_professional(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
) -> None:
    response = api_context.post(
        "/api/v1/booking",
        headers=customer_headers,
        data=booking_payload("PR_DOES_NOT_EXIST"),
    )

    assert response.status == 404
    assert response.json()["detail"] == "Professional profile not found"


@pytest.mark.parametrize("invalid_order", ["equal", "before"])
def test_create_booking_rejects_invalid_time_order(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
    invalid_order: str,
) -> None:
    start = datetime.now(timezone.utc) + timedelta(days=7)
    end = start if invalid_order == "equal" else start - timedelta(hours=1)
    response = api_context.post(
        "/api/v1/booking",
        headers=customer_headers,
        data=booking_payload(
            qa_professional_profile_id,
            start=start,
            end=end,
        ),
    )

    assert response.status == 400
    assert response.json()["detail"] == "Booking end time must be after start time"


@pytest.mark.parametrize(
    ("payload_change", "expected_status"),
    [
        ({"professional_profile_id": None}, 400),
        ({"booking_start_time": None}, 400),
        ({"booking_end_time": None}, 400),
        ({"booked_location": None}, 400),
    ],
)
def test_create_booking_rejects_missing_required_fields(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
    payload_change: dict,
    expected_status: int,
) -> None:
    payload = booking_payload(qa_professional_profile_id)
    payload.update(payload_change)

    response = api_context.post(
        "/api/v1/booking",
        headers=customer_headers,
        data=payload,
    )

    assert response.status == expected_status
    body = response.json()
    assert isinstance(body.get("detail"), list)


@pytest.mark.parametrize(
    ("latitude", "longitude"),
    [
        (-91.0, 85.3240),
        (27.7172, 181.0),
    ],
)
def test_create_booking_rejects_invalid_location(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
    qa_professional_profile_id: str,
    latitude: float,
    longitude: float,
) -> None:
    payload = booking_payload(qa_professional_profile_id)
    payload["booked_location"] = {
        "latitude": latitude,
        "longitude": longitude,
    }

    response = api_context.post(
        "/api/v1/booking",
        headers=customer_headers,
        data=payload,
    )

    assert response.status == 400
    assert isinstance(response.json().get("detail"), list)


@pytest.mark.parametrize(
    "method",
    ["get", "post"],
)
def test_booking_routes_reject_missing_authentication(
    api_context: APIRequestContext,
    qa_professional_profile_id: str,
    method: str,
) -> None:
    if method == "get":
        response = api_context.get("/api/v1/booking/me")
    else:
        response = api_context.post(
            "/api/v1/booking",
            data=booking_payload(qa_professional_profile_id),
        )

    assert response.status == 401
    assert response.json()["detail"] == "No authentication token provided"


def test_get_unknown_booking_rejects_not_found(
    api_context: APIRequestContext,
    customer_headers: dict[str, str],
) -> None:
    response = api_context.get(
        "/api/v1/booking/BK_DOES_NOT_EXIST",
        headers=customer_headers,
    )

    assert response.status == 404
    assert response.json()["detail"] == "Booking not found"
