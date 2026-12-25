from google import genai

from app.config import settings


class AIService:
    """
    Handles Gemini AI communication for Twiggy Genie.
    """

    def __init__(self):
        if not settings.gemini_api_key:
            raise RuntimeError(
                "Gemini API key is not configured."
            )

        self.client = genai.Client(
            api_key=settings.gemini_api_key
        )

        self.model = "gemini-3.5-flash-lite"
    def generate_response(self, message: str) -> str:
        if not message or not message.strip():
            raise ValueError("Message cannot be empty.")

        response = self.client.models.generate_content(
            model=self.model,
            contents=message.strip()
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return response.text.strip()


ai_service = AIService()