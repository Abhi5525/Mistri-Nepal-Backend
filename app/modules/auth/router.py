from fastapi import APIRouter, Depends, HTTPException

from app.core.security.security import get_current_user, verify_password
from app.modules.auth import service
from app.modules.auth.schemas import (
    JwtPayload,
    LoginData,
    LoginResponse,
    UserLogin,
    UserRegister,
    UserRegistrationSuccessResponse,
)
from app.modules.users.dependencies import get_user_service
from app.modules.users.schemas import (
    AccountDeletionRequest,
    AccountDeletionResponse,
    FcmTokenUpdateRequest,
    FcmTokenUpdateResponse,
    PasswordChangeRequest,
    PasswordChangeResponse,
    UserDetailResponse,
    UserResponse,
    UserUpdate,
)
from app.modules.users.service import UserService

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])


@auth_router.post("/register", response_model=UserRegistrationSuccessResponse)
async def register(
    data: UserRegister,
    user_service: UserService = Depends(get_user_service),
) -> UserRegistrationSuccessResponse:
    final_result: UserResponse = await service.register_user(
        user_data=data,
        user_service=user_service,
    )
    return UserRegistrationSuccessResponse(data=final_result)


@auth_router.post("/login", response_model=LoginResponse)
async def login(
    data: UserLogin,
    user_service: UserService = Depends(get_user_service),
):
    try:
        access, refresh, user = await service.login_user(
            phone_number=data.phone_number,
            password=data.password,
            user_service=user_service,
        )

        return LoginResponse(
            data=LoginData(access_token=access, refresh_token=refresh, user=user)
        )

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(
            status_code=500, detail="Internal server error " + str(e)
        )


# ✅ GET CURRENT USER PROFILE
@auth_router.get("/me", response_model=UserDetailResponse)
async def get_current_user_profile(
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Get current authenticated user's profile"""
    user = await user_service.get_user_with_details(user_id=current_user.sub)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


# ✅ UPDATE CURRENT USER PROFILE
@auth_router.patch("/me", response_model=UserDetailResponse)
async def update_current_user_profile(
    data: UserUpdate,
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Update current user's profile"""
    user = await user_service.update_user_profile(
        user_id=current_user.sub,
        full_name=data.full_name,
        email=data.email,
    )

    return user


# ✅ CHANGE PASSWORD
@auth_router.post("/me/change-password", response_model=PasswordChangeResponse)
async def change_password(
    data: PasswordChangeRequest,
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Change current user's password"""
    await user_service.change_password(
        user_id=current_user.sub,
        old_password=data.old_password,
        new_password=data.new_password,
    )

    return PasswordChangeResponse()


# ✅ UPDATE FCM TOKEN
@auth_router.post("/me/fcm-token", response_model=FcmTokenUpdateResponse)
async def update_fcm_token(
    data: FcmTokenUpdateRequest,
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Update FCM token for push notifications"""
    await user_service.update_fcm_token(
        user_id=current_user.sub,
        fcm_token=data.fcm_token,
    )

    return FcmTokenUpdateResponse()


# ✅ DELETE ACCOUNT
@auth_router.delete("/me", response_model=AccountDeletionResponse)
async def delete_account(
    data: AccountDeletionRequest,
    current_user: JwtPayload = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    """Delete current user's account"""
    # Verify password before deletion
    user = await user_service.get_authenticated_user(
        user_id=current_user.sub,
        role=current_user.role,
    )

    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid password")

    await user_service.delete_user_account(user_id=current_user.sub)

    return AccountDeletionResponse()
