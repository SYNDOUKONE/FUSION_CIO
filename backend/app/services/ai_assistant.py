from __future__ import annotations

import json
import os
from typing import Any

import httpx

from ..models import Anomaly


class AIAssistant:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    @staticmethod
    def _fallback(anomaly: Anomaly) -> dict[str, Any]:
        return {
            "anomaly_id": anomaly.id,
            "explanation": anomaly.message,
            "recommended_action": anomaly.suggestion,
            "source": "rules",
        }

    async def assist(self, anomalies: list[Anomaly]) -> dict[str, Any]:
        if not anomalies:
            return {"ai_enabled": False, "assistance": []}
        if not self.api_key:
            return {
                "ai_enabled": False,
                "model": self.model,
                "assistance": [self._fallback(anomaly) for anomaly in anomalies],
                "message": "Clé Gemini absente : assistance basée sur les règles métier.",
            }
        selected = anomalies[:10]
        payload = [
            {
                "anomaly_id": anomaly.id,
                "code": anomaly.code,
                "establishment": anomaly.establishment,
                "level": anomaly.level,
                "discipline": anomaly.discipline,
                "message": anomaly.message,
            }
            for anomaly in selected
        ]
        prompt = (
            "Tu es un assistant des statistiques scolaires ivoiriennes. "
            "Explique chaque anomalie et propose une action corrective précise, sans inventer de valeurs. "
            "Réponds uniquement avec un tableau JSON de cette forme : "
            '[{"anomaly_id":"...","explanation":"...","recommended_action":"..."}]. '
            "Ne renvoie aucune donnée chiffrée nouvelle.\n" + json.dumps(payload, ensure_ascii=False)
        )
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                    params={"key": self.api_key},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
                    },
                )
                response.raise_for_status()
                body = response.json()
                text = body["candidates"][0]["content"]["parts"][0]["text"]
                text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(text)
                if not isinstance(parsed, list):
                    raise ValueError("Réponse Gemini non tabulaire")
                by_id = {item.get("anomaly_id"): item for item in parsed if isinstance(item, dict)}
                assistance = []
                for anomaly in selected:
                    item = by_id.get(anomaly.id, {})
                    assistance.append(
                        {
                            "anomaly_id": anomaly.id,
                            "explanation": item.get("explanation") or anomaly.message,
                            "recommended_action": item.get("recommended_action") or anomaly.suggestion,
                            "source": "gemini",
                        }
                    )
                return {"ai_enabled": True, "model": self.model, "assistance": assistance}
        except (httpx.HTTPError, KeyError, IndexError, ValueError, json.JSONDecodeError):
            return {
                "ai_enabled": False,
                "model": self.model,
                "assistance": [self._fallback(anomaly) for anomaly in selected],
                "message": "Gemini indisponible : assistance basée sur les règles métier.",
            }
