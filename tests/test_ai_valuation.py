import unittest
from unittest.mock import AsyncMock, patch

from app.service.ai.client import _normalize_chat_completions_url
from app.service.ai.analyzer import generate_valuation


class AIValuationModelTest(unittest.IsolatedAsyncioTestCase):
    def test_base_url_is_normalized(self):
        self.assertEqual(
            _normalize_chat_completions_url("https://api.example.com/v1/"),
            "https://api.example.com/v1/chat/completions",
        )
        self.assertEqual(
            _normalize_chat_completions_url("https://api.example.com/v1/chat/completions"),
            "https://api.example.com/v1/chat/completions",
        )

    async def test_request_model_is_forwarded_and_reported(self):
        with (
            patch("app.service.ai.analyzer.build_financial_context", return_value={}),
            patch("app.service.ai.analyzer.build_system_prompt", return_value="system"),
            patch("app.service.ai.analyzer.build_user_prompt", return_value="user"),
            patch("app.service.ai.analyzer.chat", new=AsyncMock(return_value="analysis")) as chat,
        ):
            result = await generate_valuation(
                "600519.SH",
                db=object(),
                api_url="https://example.com/v1/chat/completions",
                api_key="secret",
                model="custom-model",
            )

        self.assertEqual(result["model_used"], "custom-model")
        chat.assert_awaited_once_with(
            "system",
            "user",
            model="custom-model",
            api_url="https://example.com/v1/chat/completions",
            api_key="secret",
        )


if __name__ == "__main__":
    unittest.main()
