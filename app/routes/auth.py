from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import (
    DUMMY_PASSWORD_HASH,
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    unauthorized,
)
from app.config import get_settings
from app.database import get_db
from app.schemas import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    TokenResponse,
    UserResponse,
)


router = APIRouter(prefix="/api", tags=["Authentication"])
settings = get_settings()


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=201,
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    hashed = hash_password(data.password.get_secret_value())

    try:
        user_id = db.execute(
            text("""
                SELECT public.register_user(
                    :email, :password_hash, :credits
                )
            """),
            {
                "email": email,
                "password_hash": hashed,
                "credits": settings.initial_credits,
            },
        ).scalar_one()

        db.commit()

    except IntegrityError as exc:
        db.rollback()

        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="An account with this email already exists",
            ) from None

        raise

    return {
        "id": user_id,
        "message": "Registration successful",
    }


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    email = str(data.email).lower()

    user = db.execute(
        text("SELECT * FROM public.lookup_login(:email)"),
        {"email": email},
    ).mappings().first()

    password_hash = (
        user["password_hash"]
        if user else DUMMY_PASSWORD_HASH
    )

    valid_password = verify_password(
        data.password.get_secret_value(),
        password_hash,
    )

    if user is None or not valid_password:
        raise unauthorized()

    return {
        "access_token": create_access_token(user["id"]),
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def get_profile(user=Depends(get_current_user)):
    return {
        **user,
        "available_credits": (
            user["credit_balance"] - user["reserved_credits"]
        ),
    }
