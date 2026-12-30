from playwright.sync_api import APIRequestContext


def test_api_health(api_context: APIRequestContext) -> None:
    response = api_context.get("/api/v1/health")

    assert response.status == 200
    body = response.json()
    assert isinstance(body, dict)
    assert body.get("status") == "ok"
    assert isinstance(body.get("app_name"), str)
    assert isinstance(body.get("app_version"), str)


def test_qa_user_can_log_in(
    api_context: APIRequestContext,
    qa_credentials: dict[str, str],
) -> None:
    response = api_context.post(
        "/api/v1/auth/login",
        data=qa_credentials,
    )

    assert response.status == 200
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get("message"), str)

    data = body.get("data")
    assert isinstance(data, dict)
    assert isinstance(data.get("access_token"), str)
    assert data["access_token"].strip()
    assert isinstance(data.get("refresh_token"), str)

    user = data.get("user")
    assert isinstance(user, dict)
    assert isinstance(user.get("id"), str)
    assert isinstance(user.get("full_name"), str)
    assert isinstance(user.get("phone_number"), str)
    assert "email" in user


def test_authenticated_user_can_retrieve_profile(
    api_context: APIRequestContext,
    authenticated_headers: dict[str, str],
) -> None:
    response = api_context.get(
        "/api/v1/auth/me",
        headers=authenticated_headers,
    )

    assert response.status == 200
    profile = response.json()
    assert isinstance(profile, dict)
    assert isinstance(profile.get("id"), str)
    assert isinstance(profile.get("full_name"), str)
    assert isinstance(profile.get("phone_number"), str)
    assert isinstance(profile.get("is_active"), bool)


def test_skills_list_has_pagination(
    api_context: APIRequestContext,
) -> None:
    response = api_context.get(
        "/api/v1/skills",
        params={"page": 1, "size": 10},
    )

    assert response.status == 200
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get("message"), str)
    assert isinstance(body.get("data"), list)

    pagination = body.get("paginationMeta")
    assert isinstance(pagination, dict)
    assert isinstance(pagination.get("totalPage"), int)
    assert isinstance(pagination.get("currentPage"), int)
    assert isinstance(pagination.get("pageSize"), int)
    assert isinstance(pagination.get("totalRecords"), int)


# def test_professionals_can_be_searched_by_location(
#     api_context: APIRequestContext,
#     qa_district: str,
# ) -> None:
#     response = api_context.get(
#         "/api/v1/professionals/search/location",
#         params={"district": qa_district, "page": 1, "size": 10},
#     )

#     assert response.status == 200
#     body = response.json()
#     assert isinstance(body.get("data"), list)


def test_authenticated_user_can_retrieve_bookings(
    api_context: APIRequestContext,
    authenticated_headers: dict[str, str],
) -> None:
    response = api_context.get(
        "/api/v1/booking/me",
        headers=authenticated_headers,
        params={"page": 1, "size": 10},
    )

    assert response.status == 200
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get("message"), str)
    assert isinstance(body.get("data"), list)

    pagination = body.get("paginationMeta")
    assert isinstance(pagination, dict)
    assert isinstance(pagination.get("totalPage"), int)
    assert isinstance(pagination.get("currentPage"), int)
    assert isinstance(pagination.get("pageSize"), int)
    assert isinstance(pagination.get("totalRecords"), int)
