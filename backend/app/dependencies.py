from __future__ import annotations

from dotenv import load_dotenv

from .services.ai_assistant import AIAssistant
from .services.storage import Storage

load_dotenv()
storage = Storage()


def get_storage() -> Storage:
    return storage


def get_ai_assistant() -> AIAssistant:
    return AIAssistant()
