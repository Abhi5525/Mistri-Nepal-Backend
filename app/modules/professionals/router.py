import math

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enum.role_enum import RoleEnum
from app.common.pagination import PaginationMeta, PaginationQuery
from app.core.db.database import get_db
from app.core.security.security import get_current_user
from app.modules.auth.schemas import JwtPayload
from app.modules.professionals import service
from app.modules.professionals.schemas import (
    PaginatedProfessionalResponse,
    ProfessionalProfileResponse,
    ProfessionalProfileUpdate,

)

prof_router = APIRouter(prefix="/professionals", tags=["Professional"])


# ✅ GET OWN PROFESSIONAL PROFILE
@prof_router.get("/me", response_model=ProfessionalProfileResponse)
async def get_my_profile(
    current_user: JwtPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user's professional profile"""
    result = await service.get_professional_by_user_id(db=db, user_id=current_user.sub)
    
    if not result:
        raise HTTPException(status_code=404, detail="Professional profile not found")
    
    return result


# ✅ GET PROFESSIONAL PROFILE BY ID
@prof_router.get("/{profile_id}", response_model=ProfessionalProfileResponse)
async def get_professional_by_id(
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get professional profile by ID"""
    result = await service.get_professional_by_id(db=db, profile_id=profile_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Professional profile not found")
    
    return result


# ✅ UPDATE OWN PROFESSIONAL PROFILE
@prof_router.patch("/me", response_model=ProfessionalProfileResponse)
async def update_my_profile(
    data: ProfessionalProfileUpdate,
    current_user: JwtPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update current user's professional profile"""
    # Get current profile first
    profile = await service.get_professional_by_user_id(db=db, user_id=current_user.sub)
    
    if not profile:
        raise HTTPException(status_code=404, detail="Professional profile not found")
    
    # Update with provided fields
    result = await service.update_professional_profile(
        db=db,
        profile_id=profile.professional_profile_id,
        **data.model_dump(exclude_unset=True)
    )
    
    return result


# ✅ UPDATE PROFESSIONAL PROFILE (ADMIN)
@prof_router.patch("/{profile_id}", response_model=ProfessionalProfileResponse)
async def update_professional(
    profile_id: str,
    data: ProfessionalProfileUpdate,
    current_user: JwtPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update professional profile (admin only)"""
    if current_user.role != RoleEnum.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can update other professional profiles")
    
    result = await service.update_professional_profile(
        db=db,
        profile_id=profile_id,
        **data.model_dump(exclude_unset=True)
    )
    
    return result


# ✅ GET PROFESSIONAL BY USER ID
@prof_router.get("/user/{user_id}", response_model=ProfessionalProfileResponse)
async def get_by_user_id(
    user_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get professional profile by user ID"""
    result = await service.get_professional_by_user_id(db=db, user_id=user_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Professional profile not found")
    
    return result


# # ✅ ADD SKILL TO PROFESSIONAL
# @prof_router.post("/{profile_id}/skills", response_model=ProfessionalProfileResponse)
# async def add_skill(
#     profile_id: str,
#     data: SkillAssignmentRequest,
#     current_user: JwtPayload = Depends(get_current_user),
#     db: AsyncSession = Depends(get_db),
# ):
#     """Add a skill to professional profile"""
#     # Get professional profile
#     profile = await service.get_professional_by_id(db=db, profile_id=profile_id)
    
#     if not profile:
#         raise HTTPException(status_code=404, detail="Professional profile not found")
    
#     # Only professional or admin can add skills to their profile
#     if profile.user_id != current_user.sub and current_user.role != RoleEnum.ADMIN:
#         raise HTTPException(status_code=403, detail="You can only add skills to your own profile")
    
#     result = await service.add_skill_to_professional(
#         db=db,
#         profile_id=profile_id,
#         skill_id=data.skill_id
#     )
    
#     return result


# ✅ REMOVE SKILL FROM PROFESSIONAL
@prof_router.delete("/{profile_id}/skills/{skill_id}", response_model=ProfessionalProfileResponse)
async def remove_skill(
    profile_id: str,
    skill_id: int,
    current_user: JwtPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a skill from professional profile"""
    # Get professional profile
    profile = await service.get_professional_by_id(db=db, profile_id=profile_id)
    
    if not profile:
        raise HTTPException(status_code=404, detail="Professional profile not found")
    
    # Only professional or admin can remove skills from their profile
    if profile.user_id != current_user.sub and current_user.role != RoleEnum.ADMIN:
        raise HTTPException(status_code=403, detail="You can only remove skills from your own profile")
    
    result = await service.remove_skill_from_professional(
        db=db,
        profile_id=profile_id,
        skill_id=skill_id
    )
    
    return result




# ✅ GET PENDING PROFESSIONALS (ADMIN)
@prof_router.get("/admin/pending", response_model=PaginatedProfessionalResponse)
async def get_pending_professionals(
    pagination: PaginationQuery = Depends(),
    current_user: JwtPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all pending professional profiles (admin only)"""
    if current_user.role != RoleEnum.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can view pending professionals")
    
    professionals, total_records = await service.get_pending_professionals(
        db=db, offset=pagination.offset, limit=pagination.size
    )

    total_pages = (
        math.ceil(total_records / pagination.size) if total_records > 0 else 0
    )

    return PaginatedProfessionalResponse(
        message="Pending professionals retrieved successfully",
        data=professionals,
        paginationMeta=PaginationMeta(
            totalPage=total_pages,
            currentPage=pagination.page,
            pageSize=pagination.size,
            totalRecords=total_records,
        ),
    )


# ✅ SEARCH PROFESSIONALS BY LOCATION
@prof_router.get("/search/location", response_model=PaginatedProfessionalResponse)
async def search_by_location(
    district: str,
    skill_id: int | None = None,
    pagination: PaginationQuery = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """Search professionals by district and optional skill"""
    professionals, total_records = await service.search_professionals_by_location(
        db=db,
        district=district,
        skill_id=skill_id,
        offset=pagination.offset,
        limit=pagination.size,
    )

    total_pages = (
        math.ceil(total_records / pagination.size) if total_records > 0 else 0
    )

    return PaginatedProfessionalResponse(
        message="Professionals retrieved successfully",
        data=professionals,
        paginationMeta=PaginationMeta(
            totalPage=total_pages,
            currentPage=pagination.page,
            pageSize=pagination.size,
            totalRecords=total_records,
        ),
    )

