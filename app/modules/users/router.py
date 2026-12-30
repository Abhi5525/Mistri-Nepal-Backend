import math

from fastapi import APIRouter, Depends, HTTPException

from app.common.enum.role_enum import RoleEnum
from app.common.pagination import PaginationMeta, PaginationQuery
from app.core.security.security import get_current_user
from app.modules.auth.schemas import JwtPayload
from app.modules.users.dependencies import get_user_service
from app.modules.users.schemas import (
    PaginatedUserResponse,
    UserDetailResponse,
)
from app.modules.users.service import UserService

user_router = APIRouter(prefix="/users", tags=["User Management"])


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


# ✅ SEARCH USERS (ADMIN)
@user_router.get("/search", response_model=PaginatedUserResponse)
async def search_users(
    query: str | None = None,
    pagination: PaginationQuery = Depends(),
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Search users by phone number, name, or email (admin only)"""
    if current_user.role != RoleEnum.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can search users")

    results, total_records = await user_service.search_users(
        query=query,
        offset=pagination.offset,
        limit=pagination.size,
    )

    total_pages = (
        math.ceil(total_records / pagination.size) if total_records > 0 else 0
    )

    return PaginatedUserResponse(
        message="Users retrieved successfully",
        data=results,
        paginationMeta=PaginationMeta(
            totalPage=total_pages,
            currentPage=pagination.page,
            pageSize=pagination.size,
            totalRecords=total_records,
        ),
    )


# ✅ GET ALL USERS (ADMIN)
@user_router.get("/admin/all", response_model=PaginatedUserResponse)
async def get_all_users(
    pagination: PaginationQuery = Depends(),
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Get all users with pagination (admin only)"""
    if current_user.role != RoleEnum.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can view all users")

    users, total_records = await user_service.get_all_users(
        offset=pagination.offset, limit=pagination.size
    )

    total_pages = (
        math.ceil(total_records / pagination.size) if total_records > 0 else 0
    )

    return PaginatedUserResponse(
        message="Users retrieved successfully",
        data=users,
        paginationMeta=PaginationMeta(
            totalPage=total_pages,
            currentPage=pagination.page,
            pageSize=pagination.size,
            totalRecords=total_records,
        ),
    )
