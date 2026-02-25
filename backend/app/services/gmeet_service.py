"""
Google Meet Bot — Browser automation via Playwright.

Joins unauthenticated, captures tab audio via JS MediaRecorder,
stays until host ends meeting or bot is cancelled.
"""

import asyncio
import logging
import re
import os
import base64
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_active_bots: dict[str, "GoogleMeetSession"] = {}
_AUDIO_DIR = Path(__file__).resolve().parent.parent.parent / "recordings"
_AUDIO_DIR.mkdir(exist_ok=True)


def extract_meet_code(meeting_link: str) -> Optional[str]:
    m = re.search(r"meet\.google\.com/([a-z]{3}-[a-z]{4}-[a-z]{3})", meeting_link)
    return m.group(1) if m else None


async def _launch_browser(pw):
    launch_args = [
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-extensions",
        "--disable-features=TranslateUI",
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


class GoogleMeetSession:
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

            logger.info(f"Navigating to Google Meet: {self.meeting_link}")
            await self.page.goto(self.meeting_link, wait_until="domcontentloaded", timeout=30_000)
            await asyncio.sleep(8)
            try:
                await self.page.wait_for_load_state("networkidle", timeout=10_000)
            except Exception:
                pass

            current = self.page.url
            if "accounts.google.com" in current:
                logger.warning("Redirected to Google sign-in — retrying direct")
                await self.page.goto(self.meeting_link, wait_until="domcontentloaded", timeout=30_000)
                await asyncio.sleep(8)

            logger.info(f"Meet page loaded: {await self.page.title()} — {self.page.url}")

            # Detect meeting ended
            try:
                ended = self.page.locator('button:has-text("Return to home screen")')
                if await ended.is_visible(timeout=2000):
                    await self._cleanup()
                    return {"success": False, "message": "The meeting has ended or is not currently available."}
            except Exception:
                pass

            # Detect "can't join"
            try:
                body = await self.page.evaluate("() => document.body.innerText.substring(0, 1000)")
                if "can't join" in body.lower():
                    await self._cleanup()
                    return {"success": False, "message": "Cannot join this meeting."}
            except Exception:
                pass

            await self._dismiss_tooltips()
            await self._fill_name("Meeting Notes Bot")
            await asyncio.sleep(2)
            await self._mute_devices()

            joined = await self._click_join()
            if joined:
                self.is_joined = True
                _active_bots[self.meeting_id] = self
                title = await self.page.title()
                logger.info(f"Google Meet bot joined: {self.meeting_link}")

                # Start audio capture
                await self._start_audio_capture()

                return {"success": True,
                        "message": f"Bot joined Google Meet ({title}). Waiting for host approval if needed."}
            else:
                # Save debug screenshot before cleanup
                try:
                    ss_path = _AUDIO_DIR / f"{self.meeting_id}_debug.png"
                    await self.page.screenshot(path=str(ss_path), full_page=True)
                    body = await self.page.evaluate("() => document.body.innerText.substring(0, 800)")
                    logger.error(f"Join failed. Page text: {body[:300]}")
                except Exception:
                    pass
                await self._cleanup()
                return {"success": False, "message": "Could not find the Join button."}

        except Exception as e:
            logger.error(f"Google Meet join failed: {e}", exc_info=True)
            await self._cleanup()
            return {"success": False, "message": f"Browser join failed: {e}"}

    async def leave(self):
        await self._stop_audio_capture()
        try:
            if self.page and not self.page.is_closed():
                for sel in ['button[aria-label="Leave call"]', 'button[aria-label*="Leave" i]',
                            'button:has-text("Leave")']:
                    try:
                        btn = self.page.locator(sel).first
                        if await btn.is_visible(timeout=2000):
                            await btn.click()
                            await asyncio.sleep(1)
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
            # Check if meeting has ended
            try:
                ended = self.page.locator('button:has-text("Return to home screen")')
                if await ended.is_visible(timeout=1500):
                    self.is_joined = False
                    await self._stop_audio_capture()
                    return {"connected": False, "message": "Meeting has ended"}
            except Exception:
                pass
            try:
                body = await self.page.evaluate("() => document.body.innerText.substring(0, 500)")
                for phrase in ["removed from", "call ended", "you left", "meeting has ended"]:
                    if phrase in body.lower():
                        self.is_joined = False
                        await self._stop_audio_capture()
                        return {"connected": False, "message": "Meeting has ended"}
            except Exception:
                pass
            return {"connected": True, "message": "Connected to Google Meet"}
        except Exception:
            return {"connected": False, "message": "Connection lost"}

    def get_audio_path(self) -> Optional[str]:
        return self._audio_path

    # ── Audio capture ────────────────────────────────────────

    async def _start_audio_capture(self):
        """Inject JS to capture all audio from the meeting tab."""
        try:
            await self.page.evaluate("""() => {
                window.__audioChunks = [];
                window.__recording = true;
                
                const ctx = new AudioContext({ sampleRate: 16000 });
                const dest = ctx.createMediaStreamDestination();
                
                function captureMedia() {
                    document.querySelectorAll('audio, video').forEach(el => {
                        try {
                            if (!el.__captured) {
                                const src = ctx.createMediaElementSource(el);
                                src.connect(dest);
                                src.connect(ctx.destination);
                                el.__captured = true;
                            }
                        } catch(e) {}
                    });
                }
                captureMedia();
                window.__captureInterval = setInterval(captureMedia, 3000);
                
                const recorder = new MediaRecorder(dest.stream, { mimeType: 'audio/webm;codecs=opus' });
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
                recorder.start(5000);
            }""")
            self._recording = True
            logger.info("Audio capture started via JS MediaRecorder")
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
                if (window.__recorder && window.__recorder.state !== 'inactive') {
                    window.__recorder.stop();
                }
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
                size = os.path.getsize(audio_path)
                logger.info(f"Audio saved: {audio_path} ({size} bytes)")
            else:
                logger.warning("No audio chunks captured")
        except Exception as e:
            logger.warning(f"Error stopping audio capture: {e}")
        self._recording = False

    # ── UI helpers ───────────────────────────────────────────

    async def _dismiss_tooltips(self):
        for sel in ['button:has-text("Got it")', 'button:has-text("OK")', 'button:has-text("Dismiss")',
                     'button:has-text("Accept all")', 'button:has-text("Accept")', 'button:has-text("I agree")']:
            try:
                btns = self.page.locator(sel)
                count = await btns.count()
                for i in range(count):
                    try:
                        btn = btns.nth(i)
                        if await btn.is_visible(timeout=1000):
                            await btn.click()
                            await asyncio.sleep(0.5)
                    except Exception:
                        continue
            except Exception:
                continue

    async def _fill_name(self, name: str):
        for sel in ['input[placeholder="Your name"]', 'input[aria-label="Your name"]',
                     'input[placeholder*="name" i]', 'input[type="text"]']:
            try:
                el = self.page.locator(sel).first
                if await el.is_visible(timeout=3000):
                    await el.clear()
                    await el.fill(name)
                    logger.info(f"Entered display name via {sel}")
                    await asyncio.sleep(0.5)
                    return
            except Exception:
                continue
        logger.info("No name input found — likely authenticated")

    async def _mute_devices(self):
        try:
            await self.page.keyboard.press("Control+d")
            await asyncio.sleep(0.3)
            await self.page.keyboard.press("Control+e")
            await asyncio.sleep(0.3)
            logger.info("Muted mic/camera via keyboard shortcuts")
        except Exception:
            pass

    async def _click_join(self) -> bool:
        try:
            await self.page.wait_for_selector(
                'button:has-text("Ask to join"), button:has-text("Join now"), button:has-text("Join")',
                state="visible", timeout=15_000
            )
        except Exception:
            logger.warning("Timed out waiting for join button")

        for sel in ['button:has-text("Ask to join")', 'button:has-text("Join now")',
                     'button[jsname="Qx7uuf"]', 'button:has-text("Join")']:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=5000):
                    await btn.click()
                    logger.info(f"Clicked join button: {sel}")
                    await asyncio.sleep(4)

                    # After clicking "Ask to join", wait for host approval (up to 60s)
                    if "ask to join" in sel.lower():
                        logger.info("Waiting for host to approve join request...")
                        for _ in range(12):  # 12 x 5s = 60s
                            try:
                                body = await self.page.evaluate("() => document.body.innerText.substring(0, 500)")
                                if any(p in body.lower() for p in ["you're in the meeting", "presentation", "people"]):
                                    logger.info("Host approved — now in meeting")
                                    return True
                                if "denied" in body.lower() or "can't join" in body.lower():
                                    logger.warning("Join request was denied")
                                    return False
                            except Exception:
                                pass
                            await asyncio.sleep(5)

                    return True
            except Exception:
                continue

        # Fallback: any button with "join" text
        try:
            buttons = self.page.locator("button")
            count = await buttons.count()
            for i in range(count):
                text = (await buttons.nth(i).text_content() or "").strip()
                if await buttons.nth(i).is_visible(timeout=500) and "join" in text.lower():
                    await buttons.nth(i).click()
                    logger.info(f"Clicked fallback button: '{text}'")
                    await asyncio.sleep(4)
                    return True
        except Exception:
            pass
        return False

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

async def join_meeting(meeting_link: str, meeting_id: str) -> dict:
    code = extract_meet_code(meeting_link)
    if not code:
        return {"success": False, "message": "Invalid Google Meet link."}

    if meeting_id in _active_bots:
        existing = _active_bots[meeting_id]
        st = await existing.get_status()
        if st["connected"]:
            return {"success": True, "message": "Bot is already in this meeting"}
        await existing._cleanup()

    session = GoogleMeetSession(meeting_link, meeting_id)
    return await session.join()


async def leave_meeting(meeting_id: str) -> dict:
    session = _active_bots.get(meeting_id)
    if not session:
        return {"success": False, "message": "No active Google Meet bot"}
    await session.leave()
    return {"success": True, "message": "Bot left Google Meet"}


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
