from playwright.sync_api import APIRequestContext, APIResponse


class BookingAPI:
    def __init__(self, api_context: APIRequestContext):
        self.api_context = api_context

    def create(
        self,
        headers: dict[str, str],
        payload: dict,
    ) -> APIResponse:
        return self.api_context.post(
            "/api/v1/booking",
            headers=headers,
            data=payload,
        )

    def list_my(
        self,
        headers: dict[str, str],
        page: int = 1,
        size: int = 10,
    ) -> APIResponse:
        return self.api_context.get(
            "/api/v1/booking/me",
            headers=headers,
            params={"page": page, "size": size},
        )

    def get(self, booking_id: str, headers: dict[str, str]) -> APIResponse:
        return self.api_context.get(
            f"/api/v1/booking/{booking_id}",
            headers=headers,
        )
