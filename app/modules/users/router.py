import math

from fastapi import APIRouter, Depends, HTTPException

from app.common.enum.role_enum import RoleEnum
from app.common.pagination import PaginationMeta
from app.core.security.security import get_current_user
from app.modules.auth.schemas import JwtPayload
from app.modules.users.dependencies import get_user_service
from app.modules.users.schemas import (
    PaginatedUserResponse,
    UserDetailResponse,
    UserListQuery,
)
from app.modules.users.service import UserService

user_router = APIRouter(prefix="/users", tags=["User Management"])


# ✅ LIST USERS (ADMIN) — pagination + role filter + name/phone/email search
# NOTE: must be declared before "/{user_id}", otherwise the path param shadows it.
@user_router.get("/list", response_model=PaginatedUserResponse)
async def list_users(
    filter_query: UserListQuery = Depends(),
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """List users with pagination, optional role filter, and name/phone/email search (admin only)"""
    if current_user.role != RoleEnum.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can list users")

    users, total_records = await user_service.list_users(
        query=filter_query.query,
        role=filter_query.role,
        offset=filter_query.offset,
        limit=filter_query.size,
    )

    total_pages = (
        math.ceil(total_records / filter_query.size) if total_records > 0 else 0
    )

    return PaginatedUserResponse(
        message="Users retrieved successfully",
        data=users,
        paginationMeta=PaginationMeta(
            totalPage=total_pages,
            currentPage=filter_query.page,
            pageSize=filter_query.size,
            totalRecords=total_records,
        ),
    )


# ✅ GET USER BY ID (ADMIN)
@user_router.get("/{user_id}", response_model=UserDetailResponse)
async def get_user_by_id(
    user_id: str,
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Get user by ID (admin only)"""
    if current_user.role != RoleEnum.ADMIN:
        raise HTTPException(
            status_code=403, detail="Only admins can view other user profiles"
        )

    user = await user_service.get_user_with_details(user_id=user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user
