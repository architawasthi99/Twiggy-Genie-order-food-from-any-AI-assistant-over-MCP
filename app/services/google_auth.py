from google.auth.transport import requests
from google.oauth2 import id_token

from app.config import settings


def verify_google_id_token(token: str) -> dict:
    if not settings.google_client_id:
        raise RuntimeError("Google authentication is not configured.")

    try:
        payload = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.google_client_id
        )

        if not payload.get("sub"):
            raise ValueError("Google account identifier is missing.")

        if not payload.get("email"):
            raise ValueError("Google account email is missing.")

        if payload.get("email_verified") is not True:
            raise ValueError("Google email address is not verified.")

        return payload

    except ValueError:
        raise ValueError("Google authentication token is invalid or expired.")
