from fastapi import APIRouter, HTTPException

from backend.schemas.auth import (
    SignupRequest,
    SigninRequest,
    AuthResponse,
    AuthUser,
)

from backend.services.supabase_service import supabase


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


# ============================================================
# SIGN UP
# ============================================================

@router.post(
    "/signup",
    response_model=AuthResponse,
)
async def signup(payload: SignupRequest):

    try:

        # ----------------------------------------------------
        # CREATE USER IN SUPABASE AUTH
        # ----------------------------------------------------

        result = supabase.auth.sign_up(
            {
                "email": payload.email,
                "password": payload.password,
                "options": {
                    "data": {
                        "full_name": payload.name,
                    }
                },
            }
        )

        user = result.user

        if not user:

            raise HTTPException(
                status_code=400,
                detail="Unable to create account.",
            )

        # ----------------------------------------------------
        # SAVE PROFILE
        # ----------------------------------------------------

        profile_data = {
            "id": str(user.id),
            "full_name": payload.name,
            "email": payload.email,
        }

        try:

            supabase \
                .table("profiles") \
                .upsert(profile_data) \
                .execute()

        except Exception as profile_error:

            print(
                "PROFILE INSERT ERROR:",
                str(profile_error),
            )

            # The Supabase account already exists.
            # Profile failure should not destroy signup.

        # ----------------------------------------------------
        # SUCCESS
        # ----------------------------------------------------

        return AuthResponse(
            success=True,
            message="Account created successfully.",
            user=AuthUser(
                id=str(user.id),
                email=user.email or payload.email,
                name=payload.name,
            ),
        )

    except HTTPException:
        raise

    except Exception as e:

        error_message = str(e)

        print(
            "SUPABASE SIGNUP ERROR:",
            error_message,
        )

        error_lower = error_message.lower()

        if (
            "already registered" in error_lower
            or "already exists" in error_lower
            or "user already registered" in error_lower
        ):

            raise HTTPException(
                status_code=409,
                detail="An account with this email already exists.",
            )

        if "rate limit" in error_lower:

            raise HTTPException(
                status_code=429,
                detail="Supabase email rate limit reached. Please wait and try again.",
            )

        raise HTTPException(
            status_code=400,
            detail=error_message,
        )


# ============================================================
# SIGN IN
# ============================================================

@router.post(
    "/signin",
    response_model=AuthResponse,
)
async def signin(payload: SigninRequest):

    try:

        # ----------------------------------------------------
        # SUPABASE CHECKS EMAIL + PASSWORD
        # ----------------------------------------------------

        result = supabase.auth.sign_in_with_password(
            {
                "email": payload.email,
                "password": payload.password,
            }
        )

        user = result.user

        if not user:

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password.",
            )

        # ----------------------------------------------------
        # GET PROFILE
        # ----------------------------------------------------

        profile = {}

        try:

            profile_result = (
                supabase
                .table("profiles")
                .select("full_name,email")
                .eq("id", str(user.id))
                .maybe_single()
                .execute()
            )

            profile = profile_result.data or {}

        except Exception as profile_error:

            print(
                "PROFILE FETCH ERROR:",
                str(profile_error),
            )

        # ----------------------------------------------------
        # GET USER NAME
        # ----------------------------------------------------

        user_metadata = user.user_metadata or {}

        name = (
            profile.get("full_name")
            or user_metadata.get("full_name")
            or user.email
            or payload.email
        )

        # ----------------------------------------------------
        # SUCCESS
        #
        # We intentionally do NOT return any token.
        # ----------------------------------------------------

        return AuthResponse(
            success=True,
            message="Signed in successfully.",
            user=AuthUser(
                id=str(user.id),
                email=user.email or payload.email,
                name=name,
            ),
        )

    except HTTPException:
        raise

    except Exception as e:

        error_message = str(e)

        print(
            "SUPABASE SIGNIN ERROR:",
            error_message,
        )

        error_lower = error_message.lower()

        if (
            "email not confirmed" in error_lower
            or "email_not_confirmed" in error_lower
        ):

            raise HTTPException(
                status_code=401,
                detail="Please confirm your email before signing in.",
            )

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )