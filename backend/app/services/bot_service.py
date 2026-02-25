"""
Bot service — manages meeting bot lifecycle.

Phase 1 will implement:
- Bot dispatch based on platform
- Audio capture pipeline
- Connection management for long meetings
"""

from enum import Enum
from abc import ABC, abstractmethod


class BotPlatform(str, Enum):
    ZOOM = "zoom"
    GOOGLE_MEET = "google_meet"
    TEAMS = "teams"


class BaseMeetingBot(ABC):
    """Abstract base for platform-specific meeting bots."""

    def __init__(self, meeting_link: str):
        self.meeting_link = meeting_link
        self.is_connected = False

    @abstractmethod
    async def join(self) -> bool:
        """Join the meeting. Returns True if successful."""
        ...

    @abstractmethod
    async def leave(self) -> bool:
        """Leave the meeting. Returns True if successful."""
        ...

    @abstractmethod
    async def get_audio_stream(self):
        """Get the audio stream from the meeting."""
        ...

    @abstractmethod
    async def get_participants(self) -> list[dict]:
        """Get list of meeting participants."""
        ...


class ZoomBot(BaseMeetingBot):
    """Zoom meeting bot — Phase 1 implementation."""

    async def join(self) -> bool:
        # TODO: Phase 1 — Zoom API integration
        raise NotImplementedError("Zoom bot not yet implemented")

    async def leave(self) -> bool:
        raise NotImplementedError("Zoom bot not yet implemented")

    async def get_audio_stream(self):
        raise NotImplementedError("Zoom bot not yet implemented")

    async def get_participants(self) -> list[dict]:
        raise NotImplementedError("Zoom bot not yet implemented")


class GoogleMeetBot(BaseMeetingBot):
    """Google Meet bot — Phase 2 (browser automation via Playwright)."""

    async def join(self) -> bool:
        # TODO: Phase 2 — Playwright-based browser automation
        raise NotImplementedError("Google Meet bot not yet implemented")

    async def leave(self) -> bool:
        raise NotImplementedError("Google Meet bot not yet implemented")

    async def get_audio_stream(self):
        raise NotImplementedError("Google Meet bot not yet implemented")

    async def get_participants(self) -> list[dict]:
        raise NotImplementedError("Google Meet bot not yet implemented")


class TeamsBot(BaseMeetingBot):
    """Microsoft Teams bot — Phase 2."""

    async def join(self) -> bool:
        # TODO: Phase 2 — Teams Bot Framework integration
        raise NotImplementedError("Teams bot not yet implemented")

    async def leave(self) -> bool:
        raise NotImplementedError("Teams bot not yet implemented")

    async def get_audio_stream(self):
        raise NotImplementedError("Teams bot not yet implemented")

    async def get_participants(self) -> list[dict]:
        raise NotImplementedError("Teams bot not yet implemented")


def get_bot_for_platform(platform: BotPlatform, meeting_link: str) -> BaseMeetingBot:
    """Factory: return the correct bot for the meeting platform."""
    bots = {
        BotPlatform.ZOOM: ZoomBot,
        BotPlatform.GOOGLE_MEET: GoogleMeetBot,
        BotPlatform.TEAMS: TeamsBot,
    }
    bot_class = bots.get(platform)
    if not bot_class:
        raise ValueError(f"Unsupported platform: {platform}")
    return bot_class(meeting_link)
