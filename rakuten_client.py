import json
from typing import Dict, List, Optional

import requests

from config import config


class RakutenChatClient:
	"""
	Minimal OpenAI-compatible chat client for Rakuten AI Gateway.

	- Uses base_url/chat/completions
	- Sends both 'api-key' and 'Ocp-Apim-Subscription-Key' headers for compatibility
	- Allows system/user messages and returns assistant text
	"""

	def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None, model: Optional[str] = None):
		self.base_url = (base_url or config.RAKUTEN_AI_BASE_URL).rstrip("/")
		self.api_key = api_key or config.RAKUTEN_AI_GATEWAY_KEY
		self.model = model or config.RAKUTEN_AI_MODEL
		self._session = requests.Session()

	def create_chat_completion(self, messages: List[Dict[str, str]], temperature: float = 0.0, max_tokens: Optional[int] = None) -> str:
		url = f"{self.base_url}/chat/completions"
		headers = {
			"api-key": self.api_key,
			"Ocp-Apim-Subscription-Key": self.api_key,
			"Content-Type": "application/json",
		}
		payload: Dict[str, object] = {
			"model": self.model,
			"messages": messages,
			"temperature": temperature,
		}
		if max_tokens is not None:
			payload["max_tokens"] = max_tokens

		response = self._session.post(url, headers=headers, data=json.dumps(payload), timeout=60)
		response.raise_for_status()
		data = response.json()
		try:
			return data["choices"][0]["message"]["content"].strip()
		except Exception as exc:  # noqa: BLE001
			raise RuntimeError(f"Unexpected response format: {data}") from exc
