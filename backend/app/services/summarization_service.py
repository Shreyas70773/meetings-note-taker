"""
Summarization service — LLM-powered meeting note generation.

Sends transcript to OpenAI GPT-4o and gets structured meeting notes
with summary, key points, and action items.
"""

import json
import logging
from typing import Optional

from openai import AsyncOpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a professional meeting notes assistant. Given a meeting transcript, produce structured notes.

Output MUST be valid JSON with this exact schema:
{
  "summary": "A concise 2-4 paragraph summary of what was discussed.",
  "key_points": ["Key point 1", "Key point 2", ...],
  "action_items": [
    {"task": "Description", "assignee": "Person or null", "priority": "high|medium|low", "due_date": "Date or null"}
  ]
}

Rules:
- Be factual — only include what was actually said.
- Preserve names and attributions accurately.
- Handle Hindi and English content — output in whichever language was spoken, or translate to English if mixed.
- If action items aren't explicitly stated, infer them from commitments ("I'll do X", "Can you handle Y").
- If the transcript is empty or too short, still return valid JSON with appropriate messages.
"""


class SummarizationService:
    """Generates structured meeting notes from transcripts via OpenAI."""

    def __init__(self):
        self.settings = get_settings()
        self._client: Optional[AsyncOpenAI] = None

    def _get_client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(api_key=self.settings.openai_api_key)
        return self._client

    async def summarize(self, transcript_text: str) -> dict:
        """Generate structured meeting notes from a transcript.

        Args:
            transcript_text: The full meeting transcript text

        Returns:
            dict with keys: summary, key_points, action_items
        """
        if not transcript_text or len(transcript_text.strip()) < 20:
            return {
                "summary": "The meeting transcript was too short or empty to generate meaningful notes.",
                "key_points": ["No significant discussion captured"],
                "action_items": [],
            }

        logger.info(f"Summarizing transcript ({len(transcript_text)} chars) via {self.settings.llm_model}")

        client = self._get_client()

        try:
            response = await client.chat.completions.create(
                model=self.settings.llm_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Meeting Transcript:\n\n{transcript_text}"},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=4096,
            )

            content = response.choices[0].message.content
            result = json.loads(content)

            # Validate expected keys
            if "summary" not in result:
                result["summary"] = "Summary could not be generated."
            if "key_points" not in result:
                result["key_points"] = []
            if "action_items" not in result:
                result["action_items"] = []

            logger.info(f"Summarization complete: {len(result['key_points'])} key points, "
                       f"{len(result['action_items'])} action items")
            return result

        except json.JSONDecodeError as e:
            logger.error(f"LLM returned invalid JSON: {e}")
            return {
                "summary": f"Summarization completed but output was malformed. Raw transcript length: {len(transcript_text)} chars.",
                "key_points": ["LLM output could not be parsed"],
                "action_items": [],
            }
        except Exception as e:
            logger.error(f"Summarization failed: {e}", exc_info=True)
            return {
                "summary": f"Summarization failed: {e}",
                "key_points": [],
                "action_items": [],
            }


# Singleton
summarization_service = SummarizationService()
