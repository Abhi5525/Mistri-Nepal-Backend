from playwright.sync_api import APIRequestContext, APIResponse


class AuthAPI:
    def __init__(self, api_context: APIRequestContext):
        self.api_context = api_context

    def register(
        self,
        full_name: str,
        phone: str,
        password: str,
        confirm_password: str,
    ) -> APIResponse:
        return self.api_context.post(
            "/api/v1/auth/register",
            data={
                "full_name": full_name,
                "phone_number": phone,
                "password": password,
                "confirm_password": confirm_password,
            },
        )

    def login(self, phone: str, password: str) -> APIResponse:
        return self.api_context.post(
            "/api/v1/auth/login",
            data={"phone_number": phone, "password": password},
        )
