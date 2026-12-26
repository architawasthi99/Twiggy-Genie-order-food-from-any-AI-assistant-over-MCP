from pathlib import Path

import firebase_admin
from firebase_admin import auth, credentials
from firebase_admin.exceptions import FirebaseError

from app.config import settings


def get_firebase_app():
    if firebase_admin._apps:
        return firebase_admin.get_app()

    credentials_path = settings.firebase_credentials_path

    if not credentials_path:
        raise RuntimeError("Firebase phone authentication is not configured.")

    path = Path(credentials_path)

    if not path.is_absolute():
        path = Path.cwd() / path

    if not path.is_file():
        raise RuntimeError("Firebase credentials file was not found.")

    credential = credentials.Certificate(str(path))

    return firebase_admin.initialize_app(credential)


def verify_firebase_id_token(id_token: str) -> dict:
    try:
        app = get_firebase_app()
        return auth.verify_id_token(
            id_token,
            app=app,
            check_revoked=True
        )

    except RuntimeError:
        raise

    except (auth.InvalidIdTokenError, auth.ExpiredIdTokenError,
            auth.RevokedIdTokenError):
        raise ValueError("Firebase authentication token is invalid or expired.")

    except FirebaseError:
        raise ValueError("Firebase authentication could not be verified.")
