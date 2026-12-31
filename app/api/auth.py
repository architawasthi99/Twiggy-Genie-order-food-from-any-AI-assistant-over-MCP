
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    FirebaseLogin,
    GoogleLogin,
    UserProfileUpdate,
    UserResponse,
    AuthResponse,
)
from app.services.security import hash_password, verify_password
from app.services.tokens import create_access_token, decode_access_token
from app.services.firebase_auth import verify_firebase_id_token
from app.services.google_auth import verify_google_id_token


router = APIRouter(prefix="/api/auth", tags=["authentication"])

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub", ""))

    except (JWTError, ValueError, TypeError):
        raise unauthorized

    user = db.get(User, user_id)

    if user is None:
        raise unauthorized

    return user


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    payload: UserRegister,
    db: Session = Depends(get_db)
):
    existing_user = db.scalar(
        select(User).where(User.email == payload.email)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        city=payload.city,
        diet=payload.diet,
        allergens=payload.allergens,
        default_budget=payload.default_budget
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    token = create_access_token(user.id)

    return AuthResponse(
        message="Registration successful",
        user=user,
        access_token=token
    )


@router.post("/login", response_model=AuthResponse)
def login_user(
    payload: UserLogin,
    db: Session = Depends(get_db)
):
    user = db.scalar(
        select(User).where(User.email == payload.email)
    )

    if (
        user is None
        or user.password_hash is None
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    token = create_access_token(user.id)

    return AuthResponse(
        message="Login successful",
        user=user,
        access_token=token
    )






@router.post("/google", response_model=AuthResponse)
def google_login(
    payload: GoogleLogin,
    db: Session = Depends(get_db)
):
    try:
        claims = verify_google_id_token(payload.id_token)
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Google authentication is not configured on the server."
        )
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Google verification failed. Please try again."
        )

    google_uid = claims.get("sub")
    email = claims.get("email", "").strip().lower()

    if not google_uid or not email:
        raise HTTPException(
            status_code=401,
            detail="A verified Google account is required."
        )

    user = db.scalar(
        select(User).where(User.google_uid == google_uid)
    )

    if user is None:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        if user is not None:
            if user.google_uid not in (None, google_uid):
                raise HTTPException(
                    status_code=409,
                    detail="This email is linked to another Google account."
                )

            user.google_uid = google_uid

        else:
            user = User(
                email=email,
                google_uid=google_uid
            )
            db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This Google account is already linked to another user."
        )

    token = create_access_token(user.id)

    return AuthResponse(
        message="Google login successful",
        user=user,
        access_token=token
    )


@router.post("/firebase", response_model=AuthResponse)
def firebase_login(
    payload: FirebaseLogin,
    db: Session = Depends(get_db)
):
    try:
        claims = verify_firebase_id_token(payload.id_token)
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Phone authentication is not configured on the server."
        )
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Phone verification failed. Please try again."
        )

    firebase_uid = claims.get("uid")
    phone_number = claims.get("phone_number")

    if not firebase_uid or not phone_number:
        raise HTTPException(
            status_code=401,
            detail="A verified phone number is required."
        )

    user = db.scalar(
        select(User).where(User.firebase_uid == firebase_uid)
    )

    if user is None:
        user = db.scalar(
            select(User).where(User.phone_number == phone_number)
        )

        if user is not None and user.firebase_uid not in (None, firebase_uid):
            raise HTTPException(
                status_code=409,
                detail="This phone number is linked to another account."
            )

        if user is None:
            user = User(
                phone_number=phone_number,
                firebase_uid=firebase_uid
            )
            db.add(user)
        else:
            user.firebase_uid = firebase_uid

    elif user.phone_number != phone_number:
        existing_phone_user = db.scalar(
            select(User).where(User.phone_number == phone_number)
        )

        if existing_phone_user is not None and existing_phone_user.id != user.id:
            raise HTTPException(
                status_code=409,
                detail="This phone number is linked to another account."
            )

        user.phone_number = phone_number

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This phone number is already registered."
        )

    token = create_access_token(user.id)

    return AuthResponse(
        message="Phone login successful",
        user=user,
        access_token=token
    )


@router.get("/me", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


@router.put("/me", response_model=UserResponse)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)

    return current_user

