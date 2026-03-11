"""Tests for Ollama client wrapper."""

import pytest
from unittest.mock import MagicMock, patch

from models.ollama_client import OllamaClient, get_ollama_client


class TestOllamaClient:
    def test_client_initialization(self):
        client = OllamaClient(host="http://localhost:11434", model="test-model", timeout=60)

        assert client.host == "http://localhost:11434"
        assert client.model == "test-model"
        assert client.timeout == 60

    def test_get_ollama_client_singleton(self):
        client1 = get_ollama_client()
        client2 = get_ollama_client()

        assert client1 is client2

    @patch("models.ollama_client.ollama", new_callable=MagicMock)
    def test_generate(self, mock_ollama):
        mock_ollama.chat.return_value = {"message": {"content": "Hello, World!"}}

        client = OllamaClient()
        response = client.generate("Test prompt")

        assert response == "Hello, World!"
        mock_ollama.chat.assert_called_once()

    @patch("models.ollama_client.ollama", new_callable=MagicMock)
    def test_is_available(self, mock_ollama):
        mock_ollama.list.return_value = {"models": [{"name": "test-model"}]}

        client = OllamaClient()
        available = client.is_available()

        assert available is True

    @patch("models.ollama_client.ollama", new_callable=MagicMock)
    def test_is_available_failure(self, mock_ollama):
        mock_ollama.list.side_effect = Exception("Connection refused")

        client = OllamaClient()
        available = client.is_available()

        assert available is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
