from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.apis.dependencies import get_current_user
from app.core.security import create_access_token, verify_password
from app.databases.auth_repository import create_user, get_user_by_email

router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=256)
    display_name: str | None = Field(default=None, max_length=120)


def public_user(user: dict) -> dict:
    return {key: value for key, value in user.items() if key != "password_hash"}


def session_response(user: dict) -> dict:
    return {"access_token": create_access_token(user["id"], user["role"]), "token_type": "bearer", "user": public_user(user)}


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(payload: Credentials):
    if "@" not in payload.email:
        raise HTTPException(status_code=422, detail="A valid email address is required")
    if get_user_by_email(str(payload.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    return session_response(create_user(str(payload.email), payload.password, payload.display_name))


@router.post("/login")
def login(payload: Credentials):
    user = get_user_by_email(str(payload.email))
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return session_response(user)


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {"user": user}
