from playwright.sync_api import APIRequestContext, APIResponse


class UserAPI:
    def __init__(self, api_context: APIRequestContext):
        self.api_context = api_context

    def get_profile(self, headers: dict[str, str]) -> APIResponse:
        return self.api_context.get("/api/v1/users/me", headers=headers)

    def update_profile(
        self,
        headers: dict[str, str],
        data: dict,
    ) -> APIResponse:
        return self.api_context.put(
            "/api/v1/users/me",
            headers=headers,
            data=data,
        )

    def change_password(
        self,
        headers: dict[str, str],
        old_password: str,
        new_password: str,
        confirm_new_password: str,
    ) -> APIResponse:
        return self.api_context.post(
            "/api/v1/users/me/change-password",
            headers=headers,
            data={
                "old_password": old_password,
                "new_password": new_password,
                "confirm_new_password": confirm_new_password,
            },
        )

    def update_fcm_token(
        self,
        headers: dict[str, str],
        token: str,
    ) -> APIResponse:
        return self.api_context.post(
            "/api/v1/users/me/fcm-token",
            headers=headers,
            data={"fcm_token": token},
        )

    def delete_account(
        self,
        headers: dict[str, str],
        password: str,
    ) -> APIResponse:
        return self.api_context.delete(
            "/api/v1/users/me",
            headers=headers,
            data={"password": password},
        )
