import secrets
import string
from datetime import datetime, timedelta, timezone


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


def generate_email() -> str:
    suffix = "".join(
        secrets.choice(string.ascii_lowercase + string.digits)
        for _ in range(10)
    )
    return f"mistri.test.{suffix}@example.com"


def booking_payload(
    professional_profile_id: str,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict:
    start = start or datetime.now(timezone.utc) + timedelta(days=7)
    end = end or start + timedelta(hours=2)
    return {
        "professional_profile_id": professional_profile_id,
        "booking_start_time": start.isoformat(),
        "booking_end_time": end.isoformat(),
        "notes": "Automated functional test booking",
        "is_for_self": True,
        "booked_location": {
            "latitude": 27.7172,
            "longitude": 85.3240,
        },
    }
