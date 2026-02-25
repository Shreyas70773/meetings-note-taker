"""
Zoom Service — Browser-based meeting joining via Zoom Web Client.

Joins via /wc/join/ URL, captures tab audio via JS MediaRecorder,
stays until meeting ends or bot is cancelled.
"""

import re
import time
import base64
import asyncio
import logging
import os
from pathlib import Path
from typing import Optional

import httpx
from app.config import get_settings

logger = logging.getLogger(__name__)

_token_cache: dict = {"token": None, "expires_at": 0}
_active_bots: dict[str, "ZoomBrowserSession"] = {}
_AUDIO_DIR = Path(__file__).resolve().parent.parent.parent / "recordings"
_AUDIO_DIR.mkdir(exist_ok=True)


# ═══════════════════════════════════════════════════════════════
#  URL helpers
# ═══════════════════════════════════════════════════════════════

def extract_meeting_id(meeting_link: str) -> Optional[str]:
    m = re.search(r"zoom\.\w+/j/(\d+)", meeting_link)
    return m.group(1) if m else None


def extract_password(meeting_link: str) -> Optional[str]:
    m = re.search(r"[?&]pwd=([^&#]+)", meeting_link)
    return m.group(1) if m else None


def extract_subdomain(meeting_link: str) -> str:
    m = re.search(r"https?://([^/]*zoom\.\w+)", meeting_link)
    return m.group(1) if m else "zoom.us"


def build_web_client_url(meeting_link: str) -> Optional[str]:
    mid = extract_meeting_id(meeting_link)
    if not mid:
        return None
    sub = extract_subdomain(meeting_link)
    pwd = extract_password(meeting_link)
    url = f"https://{sub}/wc/join/{mid}"
    if pwd:
        url += f"?pwd={pwd}"
    return url


# ═══════════════════════════════════════════════════════════════
#  REST API — optional enrichment
# ═══════════════════════════════════════════════════════════════

async def _get_access_token() -> Optional[str]:
    settings = get_settings()
    if not settings.zoom_client_id or not settings.zoom_client_secret:
        return None
    if _token_cache["token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["token"]
    creds = base64.b64encode(
        f"{settings.zoom_client_id}:{settings.zoom_client_secret}".encode()
    ).decode()
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://zoom.us/oauth/token",
                headers={"Authorization": f"Basic {creds}",
                         "Content-Type": "application/x-www-form-urlencoded"},
                data={"grant_type": "account_credentials",
                      "account_id": settings.zoom_account_id},
                timeout=10,
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
            _token_cache["token"] = data["access_token"]
            _token_cache["expires_at"] = time.time() + data.get("expires_in", 3600)
            return data["access_token"]
    except Exception:
        return None


async def enrich_meeting_info(meeting_link: str) -> Optional[dict]:
    mid = extract_meeting_id(meeting_link)
    if not mid:
        return None
    token = await _get_access_token()
    if not token:
        return None
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://api.zoom.us/v2/meetings/{mid}",
                headers={"Authorization": f"Bearer {token}"}, timeout=10,
            )
            if resp.status_code != 200:
                return None
            d = resp.json()
            return {"topic": d.get("topic"), "host_email": d.get("host_email")}
    except Exception:
        return None


# ═══════════════════════════════════════════════════════════════
#  Browser Bot
# ═══════════════════════════════════════════════════════════════

async def _launch_browser(pw):
    launch_args = [
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox", "--disable-extensions",
        "--window-size=1280,720",
        "--autoplay-policy=no-user-gesture-required",
    ]
    errors = []
    for channel in ("chrome", "msedge", None):
        try:
            kw = {"headless": False, "args": launch_args}
            if channel:
                kw["channel"] = channel
            browser = await pw.chromium.launch(**kw)
            logger.info(f"Browser launched: {channel or 'playwright-chromium'}")
            return browser
        except Exception as e:
            errors.append(f"{channel or 'chromium'}: {e}")
    raise RuntimeError("No browser available.\n" + "\n".join(errors))


class ZoomBrowserSession:
    def __init__(self, meeting_link: str, meeting_id: str):
        self.meeting_link = meeting_link
        self.meeting_id = meeting_id
        self.browser = None
        self.context = None
        self.page = None
        self.is_joined = False
        self._pw = None
        self._recording = False
        self._audio_path: Optional[str] = None

    async def join(self) -> dict:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return {"success": False, "message": "Playwright not installed."}

        web_url = build_web_client_url(self.meeting_link)
        if not web_url:
            return {"success": False, "message": "Could not parse Zoom meeting URL"}

        try:
            self._pw = await async_playwright().start()
            self.browser = await _launch_browser(self._pw)
            self.context = await self.browser.new_context(
                permissions=["camera", "microphone"],
                viewport={"width": 1280, "height": 720},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
            )
            self.page = await self.context.new_page()

            logger.info(f"Navigating to Zoom web client: {web_url}")
            await self.page.goto(web_url, wait_until="domcontentloaded", timeout=30_000)
            await asyncio.sleep(8)
            try:
                await self.page.wait_for_load_state("networkidle", timeout=10_000)
            except Exception:
                pass

            logger.info(f"Zoom page loaded: {await self.page.title()} -- {self.page.url}")

            # Dismiss banners / tooltips
            await self._dismiss_banners()
            await self._dismiss_tooltips()

            # Fill name
            await self._fill_name("Meeting Notes Bot")

            # Accept terms
            await self._accept_terms()

            # Mute preview
            await self._mute_preview()

            # Click Join
            await self._click_join()

            await asyncio.sleep(8)
            title = await self.page.title()
            logger.info(f"After join click -- title: {title}")

            # Error check
            if "error" in title.lower():
                error_msg = ""
                for sel in ['.error-message', '#error-message', '[class*="error"]']:
                    try:
                        el = self.page.locator(sel).first
                        if await el.is_visible(timeout=1000):
                            error_msg = (await el.text_content() or "").strip()
                            break
                    except Exception:
                        continue
                if not error_msg:
                    error_msg = f"Zoom page shows: {title}"
                logger.warning(f"Zoom error: {error_msg}")
                await self._cleanup()
                return {"success": False, "message": error_msg}

            # Join audio
            await self._handle_audio_dialog()

            self.is_joined = True
            _active_bots[self.meeting_id] = self
            logger.info(f"Zoom bot joined: {self.meeting_link} -- {title}")

            # Start audio capture
            await self._start_audio_capture()

            return {"success": True, "message": f"Bot joined Zoom meeting: {title}"}

        except Exception as e:
            logger.error(f"Zoom browser join failed: {e}", exc_info=True)
            await self._cleanup()
            return {"success": False, "message": f"Browser join failed: {e}"}

    async def leave(self):
        await self._stop_audio_capture()
        try:
            if self.page and not self.page.is_closed():
                for sel in ['button[aria-label*="Leave" i]', 'button:has-text("Leave")',
                            'button:has-text("End")']:
                    try:
                        btn = self.page.locator(sel).first
                        if await btn.is_visible(timeout=2000):
                            await btn.click()
                            await asyncio.sleep(1)
                            for csub in ['button:has-text("Leave Meeting")', 'button:has-text("Leave")']:
                                try:
                                    c = self.page.locator(csub).first
                                    if await c.is_visible(timeout=1500):
                                        await c.click()
                                except Exception:
                                    continue
                            break
                    except Exception:
                        continue
        except Exception:
            pass
        await self._cleanup()

    async def get_status(self) -> dict:
        if not self.is_joined or not self.page:
            return {"connected": False, "message": "Not connected"}
        try:
            if self.page.is_closed():
                self.is_joined = False
                return {"connected": False, "message": "Browser closed"}
            # Check if meeting ended
            try:
                title = await self.page.title()
                if "error" in title.lower():
                    self.is_joined = False
                    await self._stop_audio_capture()
                    return {"connected": False, "message": "Meeting has ended"}
            except Exception:
                pass
            # Check for "meeting has ended" overlay
            try:
                for txt in ["This meeting has been ended", "meeting has ended",
                            "The host has ended", "removed"]:
                    loc = self.page.locator(f'text="{txt}"')
                    if await loc.count() > 0:
                        self.is_joined = False
                        await self._stop_audio_capture()
                        return {"connected": False, "message": "Meeting has ended"}
            except Exception:
                pass
            return {"connected": True, "message": "Connected to Zoom"}
        except Exception:
            return {"connected": False, "message": "Connection lost"}

    def get_audio_path(self) -> Optional[str]:
        return self._audio_path

    # ── Audio capture ────────────────────────────────────────

    async def _start_audio_capture(self):
        try:
            await self.page.evaluate("""() => {
                window.__audioChunks = [];
                window.__recording = true;
                // Use 48kHz for high-quality capture — preprocessing will downsample
                const ctx = new AudioContext({ sampleRate: 48000 });
                const dest = ctx.createMediaStreamDestination();

                // Capture all audio/video elements including dynamically added ones
                function captureMedia() {
                    document.querySelectorAll('audio, video').forEach(el => {
                        try {
                            if (!el.__captured && !el.paused) {
                                const src = ctx.createMediaElementSource(el);
                                src.connect(dest);
                                src.connect(ctx.destination);
                                el.__captured = true;
                                console.log('[MeetingBot] Captured audio element:', el.tagName);
                            }
                        } catch(e) {}
                    });
                }
                captureMedia();
                window.__captureInterval = setInterval(captureMedia, 2000);

                // Use higher bitrate for clearer speech
                const recorderOptions = { mimeType: 'audio/webm;codecs=opus' };
                try {
                    recorderOptions.audioBitsPerSecond = 128000; // 128kbps for clear speech
                } catch(e) {}
                const recorder = new MediaRecorder(dest.stream, recorderOptions);
                window.__recorder = recorder;
                recorder.ondataavailable = (e) => {
                    if (e.data.size > 0) {
                        const reader = new FileReader();
                        reader.onloadend = () => {
                            window.__audioChunks.push(reader.result.split(',')[1]);
                        };
                        reader.readAsDataURL(e.data);
                    }
                };
                // Smaller timeslice (3s) for more frequent data capture
                recorder.start(3000);
                console.log('[MeetingBot] Audio capture started at 48kHz/128kbps');
            }""")
            self._recording = True
            logger.info("Zoom audio capture started")
        except Exception as e:
            logger.warning(f"Could not start audio capture: {e}")
            self._recording = False

    async def _stop_audio_capture(self):
        if not self._recording or not self.page:
            return
        try:
            if self.page.is_closed():
                return
            chunks_b64 = await self.page.evaluate("""() => {
                if (window.__recorder && window.__recorder.state !== 'inactive') window.__recorder.stop();
                if (window.__captureInterval) clearInterval(window.__captureInterval);
                window.__recording = false;
                return window.__audioChunks || [];
            }""")
            if chunks_b64:
                audio_path = _AUDIO_DIR / f"{self.meeting_id}.webm"
                with open(audio_path, "wb") as f:
                    for chunk in chunks_b64:
                        try:
                            f.write(base64.b64decode(chunk))
                        except Exception:
                            continue
                self._audio_path = str(audio_path)
                logger.info(f"Zoom audio saved: {audio_path} ({os.path.getsize(audio_path)} bytes)")
            else:
                logger.warning("No Zoom audio chunks captured")
        except Exception as e:
            logger.warning(f"Error stopping Zoom audio: {e}")
        self._recording = False

    # ── UI helpers ───────────────────────────────────────────

    async def _dismiss_banners(self):
        for sel in ["#onetrust-accept-btn-handler", 'button:has-text("Accept All")',
                     'button:has-text("Accept")', 'button:has-text("Got it")']:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=1500):
                    await btn.click()
                    await asyncio.sleep(0.5)
            except Exception:
                continue

    async def _dismiss_tooltips(self):
        for sel in ['button:has-text("Got it")', 'button:has-text("OK")', 'button:has-text("Dismiss")']:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=1500):
                    await btn.click()
                    await asyncio.sleep(0.5)
            except Exception:
                continue

    async def _fill_name(self, name: str):
        for sel in ["#input-for-name", "#inputname", 'input[placeholder*="name" i]', 'input[type="text"]']:
            try:
                el = self.page.locator(sel).first
                if await el.is_visible(timeout=3000):
                    await el.clear()
                    await el.fill(name)
                    logger.info(f"Filled name via {sel}")
                    await asyncio.sleep(0.5)
                    return
            except Exception:
                continue

    async def _accept_terms(self):
        for sel in ["#wc_agree1", 'input[type="checkbox"]', 'button:has-text("I Agree")', 'button:has-text("Agree")']:
            try:
                el = self.page.locator(sel).first
                if await el.is_visible(timeout=1500):
                    await el.click()
                    await asyncio.sleep(0.5)
                    return
            except Exception:
                continue

    async def _mute_preview(self):
        for sel in ['#preview-audio-control-button', 'button[aria-label="Mute"]', 'button:has-text("Mute")']:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=1500):
                    await btn.click()
                    await asyncio.sleep(0.3)
                    break
            except Exception:
                continue
        for sel in ['#preview-video-control-button', 'button[aria-label="Stop Video"]', 'button:has-text("Stop Video")']:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=1500):
                    await btn.click()
                    await asyncio.sleep(0.3)
                    break
            except Exception:
                continue

    async def _click_join(self):
        for sel in ['button:has-text("Join")', "#joinBtn", "button.btn-join", 'button[type="submit"]']:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=3000):
                    await btn.click()
                    logger.info(f"Clicked join button ({sel})")
                    await asyncio.sleep(2)
                    return
            except Exception:
                continue

    async def _handle_audio_dialog(self):
        for sel in ['button:has-text("Join Audio by Computer")', 'button:has-text("Join with Computer Audio")',
                     'button:has-text("Join Audio")', 'button:has-text("Computer Audio")']:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=3000):
                    await btn.click()
                    logger.info("Joined audio by computer")
                    return
            except Exception:
                continue

    async def _cleanup(self):
        for resource in (self.context, self.browser):
            if resource:
                try:
                    await resource.close()
                except Exception:
                    pass
        if self._pw:
            try:
                await self._pw.stop()
            except Exception:
                pass
        self.is_joined = False
        _active_bots.pop(self.meeting_id, None)


# ═══════════════════════════════════════════════════════════════
#  Top-level functions
# ═══════════════════════════════════════════════════════════════

async def join_meeting_browser(meeting_link: str, meeting_id: str) -> dict:
    if meeting_id in _active_bots:
        existing = _active_bots[meeting_id]
        st = await existing.get_status()
        if st["connected"]:
            return {"success": True, "message": "Bot is already in this meeting"}
        await existing._cleanup()
    session = ZoomBrowserSession(meeting_link, meeting_id)
    return await session.join()


async def leave_meeting(meeting_id: str) -> dict:
    session = _active_bots.get(meeting_id)
    if not session:
        return {"success": False, "message": "No active Zoom bot"}
    await session.leave()
    return {"success": True, "message": "Bot left Zoom meeting"}


async def get_bot_status(meeting_id: str) -> dict:
    session = _active_bots.get(meeting_id)
    if not session:
        return {"connected": False, "message": "No active bot"}
    return await session.get_status()


def get_audio_path(meeting_id: str) -> Optional[str]:
    session = _active_bots.get(meeting_id)
    if session:
        return session.get_audio_path()
    path = _AUDIO_DIR / f"{meeting_id}.webm"
    return str(path) if path.exists() else None
