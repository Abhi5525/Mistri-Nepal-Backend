from playwright.sync_api import APIRequestContext, APIResponse


class ReviewAPI:
    def __init__(self, api_context: APIRequestContext):
        self.api_context = api_context

    def submit_rating(
        self,
        booking_id: str,
        rating: int,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        return self.api_context.post(
            f"/api/v1/reviews/{booking_id}/rate",
            headers=headers,
            data={"rating": rating},
        )

    def submit_text(
        self,
        booking_id: str,
        review_text: str,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        return self.api_context.post(
            f"/api/v1/reviews/{booking_id}/text",
            headers=headers,
            data={"review_text": review_text},
        )

    def list_for_professional(
        self,
        professional_profile_id: str,
        skip: int = 0,
        limit: int = 10,
    ) -> APIResponse:
        return self.api_context.get(
            f"/api/v1/reviews/professional/{professional_profile_id}",
            params={"skip": skip, "limit": limit},
        )
