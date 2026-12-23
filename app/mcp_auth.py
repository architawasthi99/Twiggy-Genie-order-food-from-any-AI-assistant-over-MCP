
from jose import JWTError

from mcp.server.auth.provider import AccessToken

from app.services.tokens import decode_access_token


class TwiggyTokenVerifier:

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            payload = decode_access_token(token)

            user_id = int(payload.get("sub", ""))
            expires_at = int(payload.get("exp", 0))

            if user_id <= 0 or expires_at <= 0:
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                scopes=["user"],
                expires_at=expires_at,
                subject=str(user_id),
                claims={
                    "user_id": user_id
                }
            )

        except (JWTError, ValueError, TypeError):
            return None
