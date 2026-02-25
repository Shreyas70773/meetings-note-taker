"""
Transcription service — high-quality speech-to-text pipeline.

Uses faster-whisper (CTranslate2) locally for significantly better
accuracy than the basic OpenAI Whisper API. Includes audio preprocessing
(format conversion, resampling, normalization) and VAD filtering.

Falls back to OpenAI Whisper API if local model fails to load.
"""

import asyncio
import logging
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════
#  Audio preprocessing helpers (uses ffmpeg via subprocess)
# ═══════════════════════════════════════════════════════════════

def _find_ffmpeg() -> Optional[str]:
    """Locate ffmpeg binary."""
    for name in ("ffmpeg", "ffmpeg.exe"):
        try:
            result = subprocess.run(
                [name, "-version"],
                capture_output=True, timeout=5,
            )
            if result.returncode == 0:
                return name
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None


def _preprocess_audio(input_path: str, output_path: str) -> bool:
    """Convert any audio format to 16kHz mono WAV with normalization.

    Pipeline:
      1. Decode from any format (webm/opus, mp3, m4a, etc.)
      2. Resample to 16 kHz (optimal for Whisper)
      3. Convert to mono
      4. Apply loudnorm filter (EBU R128 normalization)
      5. Apply a gentle high-pass filter at 80Hz to reduce rumble
      6. Output as 16-bit PCM WAV

    Returns True on success.
    """
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        logger.warning("ffmpeg not found — skipping audio preprocessing")
        return False

    cmd = [
        ffmpeg,
        "-y",                       # Overwrite output
        "-i", input_path,           # Input file
        "-vn",                      # No video
        "-af", (
            "highpass=f=80,"        # Remove low-frequency rumble
            "loudnorm=I=-16:TP=-1.5:LRA=11,"  # EBU R128 normalization
            "aresample=resampler=soxr"         # High-quality resampling
        ),
        "-ar", "16000",             # 16 kHz sample rate
        "-ac", "1",                 # Mono
        "-sample_fmt", "s16",       # 16-bit PCM
        "-f", "wav",                # WAV format
        output_path,
    ]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300,
        )
        if result.returncode != 0:
            logger.error(f"ffmpeg preprocessing failed: {result.stderr[:500]}")
            return False

        out_size = os.path.getsize(output_path)
        logger.info(f"Audio preprocessed: {input_path} -> {output_path} ({out_size} bytes)")
        return True

    except subprocess.TimeoutExpired:
        logger.error("ffmpeg preprocessing timed out (>5 min)")
        return False
    except Exception as e:
        logger.error(f"Audio preprocessing error: {e}")
        return False


def _get_audio_duration(file_path: str) -> Optional[float]:
    """Get audio duration in seconds using ffprobe."""
    ffprobe = _find_ffmpeg()
    if ffprobe:
        ffprobe = ffprobe.replace("ffmpeg", "ffprobe")

    if not ffprobe:
        return None

    try:
        result = subprocess.run(
            [ffprobe, "-v", "quiet", "-show_entries", "format=duration",
             "-of", "csv=p=0", file_path],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except Exception:
        pass
    return None


# ═══════════════════════════════════════════════════════════════
#  Local Whisper engine (faster-whisper / CTranslate2)
# ═══════════════════════════════════════════════════════════════

class LocalWhisperEngine:
    """High-accuracy local transcription using faster-whisper.

    faster-whisper uses CTranslate2 for 4x faster inference than
    OpenAI's original Whisper, with identical accuracy.
    """

    def __init__(self, model_size: str = "medium"):
        self.model_size = model_size
        self._model = None
        self._available = None

    def is_available(self) -> bool:
        """Check if faster-whisper is installed and loadable."""
        if self._available is not None:
            return self._available
        try:
            import faster_whisper  # noqa: F401
            self._available = True
        except ImportError:
            logger.warning("faster-whisper not installed — local engine unavailable")
            self._available = False
        return self._available

    def _load_model(self):
        """Lazy-load the Whisper model."""
        if self._model is not None:
            return self._model

        from faster_whisper import WhisperModel

        # Detect compute type: float16 for CUDA, int8 for CPU
        device = "cpu"
        compute_type = "int8"

        try:
            import torch
            if torch.cuda.is_available():
                device = "cuda"
                compute_type = "float16"
                logger.info(f"CUDA available — using GPU for Whisper ({self.model_size})")
        except ImportError:
            pass

        logger.info(f"Loading faster-whisper model: {self.model_size} "
                     f"(device={device}, compute={compute_type})")
        logger.info("First load will download the model — this may take a few minutes...")

        self._model = WhisperModel(
            self.model_size,
            device=device,
            compute_type=compute_type,
            cpu_threads=os.cpu_count() or 4,
        )
        logger.info(f"Whisper model '{self.model_size}' loaded successfully")
        return self._model

    def transcribe(self, audio_path: str, language: Optional[str] = None,
                   prompt: Optional[str] = None) -> dict:
        """Transcribe audio using faster-whisper with optimal settings.

        Key parameters tuned for meeting audio:
          - beam_size=5: More thorough search for correct transcription
          - vad_filter=True: Skip silence, focus on speech
          - vad_parameters: Tuned for meeting-style audio
          - word_timestamps=True: Per-word timing for accurate segments
          - condition_on_previous_text=True: Better context continuity
          - temperature=0: Greedy decoding (most accurate for clear speech)
            with fallback temperatures for difficult segments
        """
        model = self._load_model()

        kwargs = {
            "beam_size": 5,
            "best_of": 5,
            "patience": 1.0,
            "word_timestamps": True,
            "vad_filter": True,
            "vad_parameters": {
                "min_silence_duration_ms": 500,   # Minimum silence gap
                "speech_pad_ms": 300,              # Pad speech segments
                "threshold": 0.35,                 # VAD sensitivity
                "min_speech_duration_ms": 250,     # Ignore very short sounds
                "max_speech_duration_s": 60,       # Max segment length
            },
            "condition_on_previous_text": True,
            "temperature": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            "compression_ratio_threshold": 2.4,
            "log_prob_threshold": -1.0,
            "no_speech_threshold": 0.6,
        }

        if language:
            kwargs["language"] = language

        if prompt:
            kwargs["initial_prompt"] = prompt

        segments_iter, info = model.transcribe(audio_path, **kwargs)

        # Collect all segments
        all_segments = []
        all_text_parts = []

        for segment in segments_iter:
            text = segment.text.strip()
            if text:
                all_text_parts.append(text)
                all_segments.append({
                    "start": round(segment.start, 2),
                    "end": round(segment.end, 2),
                    "text": text,
                })

        raw_text = " ".join(all_text_parts)
        detected_lang = info.language or "en"
        lang_prob = info.language_probability

        logger.info(f"Local Whisper transcription complete: "
                     f"{len(raw_text)} chars, {len(all_segments)} segments, "
                     f"lang={detected_lang} (prob={lang_prob:.2f}), "
                     f"duration={info.duration:.1f}s")

        return {
            "raw_text": raw_text,
            "language": detected_lang,
            "segments": all_segments,
            "duration": info.duration,
            "language_probability": lang_prob,
        }


# ═══════════════════════════════════════════════════════════════
#  OpenAI Whisper API engine (fallback)
# ═══════════════════════════════════════════════════════════════

class OpenAIWhisperEngine:
    """Fallback transcription via OpenAI Whisper API.

    Enhanced with prompt hints and preprocessing.
    Note: 25MB file size limit on the API.
    """

    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            from openai import AsyncOpenAI
            settings = get_settings()
            self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        return self._client

    async def transcribe(self, audio_path: str, language: Optional[str] = None,
                         prompt: Optional[str] = None) -> dict:
        """Transcribe via OpenAI API with enhanced parameters."""
        client = self._get_client()

        # Check file size (API limit is 25MB)
        file_size = os.path.getsize(audio_path)
        if file_size > 25 * 1024 * 1024:
            logger.warning(f"Audio file ({file_size / 1024 / 1024:.1f}MB) exceeds "
                           f"OpenAI 25MB limit — chunking required")
            return await self._transcribe_chunked(audio_path, language, prompt)

        try:
            with open(audio_path, "rb") as f:
                kwargs = {
                    "model": "whisper-1",
                    "file": f,
                    "response_format": "verbose_json",
                    "timestamp_granularities": ["segment"],
                }
                if language:
                    kwargs["language"] = language
                if prompt:
                    kwargs["prompt"] = prompt

                response = await client.audio.transcriptions.create(**kwargs)

            raw_text = response.text or ""
            detected_language = getattr(response, "language", "en") or "en"
            segments = []

            if hasattr(response, "segments") and response.segments:
                for seg in response.segments:
                    start = seg.get("start", 0) if isinstance(seg, dict) else getattr(seg, "start", 0)
                    end = seg.get("end", 0) if isinstance(seg, dict) else getattr(seg, "end", 0)
                    text = (seg.get("text", "") if isinstance(seg, dict) else getattr(seg, "text", "")).strip()
                    if text:
                        segments.append({"start": start, "end": end, "text": text})

            return {
                "raw_text": raw_text,
                "language": detected_language,
                "segments": segments,
            }

        except Exception as e:
            logger.error(f"OpenAI Whisper API failed: {e}", exc_info=True)
            return {"raw_text": f"[Transcription failed: {e}]", "language": "en", "segments": []}

    async def _transcribe_chunked(self, audio_path: str,
                                  language: Optional[str],
                                  prompt: Optional[str]) -> dict:
        """Split large audio into <25MB chunks and transcribe each."""
        ffmpeg = _find_ffmpeg()
        if not ffmpeg:
            return {"raw_text": "[Audio too large and ffmpeg not available for chunking]",
                    "language": "en", "segments": []}

        duration = _get_audio_duration(audio_path)
        if not duration:
            return {"raw_text": "[Could not determine audio duration for chunking]",
                    "language": "en", "segments": []}

        # Split into 10-minute chunks with 10s overlap
        chunk_duration = 600  # 10 minutes
        overlap = 10
        all_text = []
        all_segments = []
        offset = 0.0

        with tempfile.TemporaryDirectory() as tmpdir:
            chunk_idx = 0
            start = 0.0
            while start < duration:
                chunk_path = os.path.join(tmpdir, f"chunk_{chunk_idx}.wav")
                end = min(start + chunk_duration, duration)

                cmd = [
                    ffmpeg, "-y", "-i", audio_path,
                    "-ss", str(start), "-t", str(end - start),
                    "-ar", "16000", "-ac", "1", "-f", "wav", chunk_path,
                ]
                subprocess.run(cmd, capture_output=True, timeout=120)

                if os.path.exists(chunk_path) and os.path.getsize(chunk_path) > 1000:
                    result = await self.transcribe(chunk_path, language, prompt)
                    if result["raw_text"] and not result["raw_text"].startswith("["):
                        all_text.append(result["raw_text"])
                        for seg in result.get("segments", []):
                            seg["start"] += offset
                            seg["end"] += offset
                            all_segments.append(seg)

                offset += (chunk_duration - overlap)
                start += (chunk_duration - overlap)
                chunk_idx += 1

        return {
            "raw_text": " ".join(all_text),
            "language": language or "en",
            "segments": all_segments,
        }


# ═══════════════════════════════════════════════════════════════
#  Main transcription service
# ═══════════════════════════════════════════════════════════════

class TranscriptionService:
    """High-quality meeting transcription service.

    Strategy:
      1. Preprocess audio (convert to 16kHz WAV, normalize, filter noise)
      2. Transcribe with faster-whisper locally (best accuracy)
      3. Fall back to OpenAI Whisper API if local model unavailable
    """

    # Prompt hint to help Whisper understand meeting context
    DEFAULT_PROMPT = (
        "This is a recording of a business meeting or video call. "
        "Participants are discussing work-related topics. "
        "The audio may include multiple speakers."
    )

    def __init__(self):
        self.settings = get_settings()
        self._local_engine = LocalWhisperEngine(
            model_size=self.settings.whisper_model_size,
        )
        self._api_engine = OpenAIWhisperEngine()

    async def transcribe(self, audio_path: str,
                         language: Optional[str] = None,
                         prompt: Optional[str] = None) -> dict:
        """Transcribe an audio file with the best available engine.

        Args:
            audio_path: Path to the audio file (webm, wav, mp3, m4a, etc.)
            language: Optional language hint (e.g. "en", "hi")
            prompt: Optional context prompt to improve accuracy

        Returns:
            dict with keys: raw_text, language, segments
        """
        path = Path(audio_path)
        if not path.exists():
            logger.error(f"Audio file not found: {audio_path}")
            return {"raw_text": "", "language": "en", "segments": []}

        file_size = os.path.getsize(audio_path)
        if file_size < 1000:
            logger.warning(f"Audio file too small ({file_size} bytes), likely empty")
            return {
                "raw_text": "[No audio captured — meeting may have been silent or audio capture failed]",
                "language": "en",
                "segments": [],
            }

        logger.info(f"Transcription pipeline started: {audio_path} ({file_size:,} bytes)")

        # Use provided prompt or default
        effective_prompt = prompt or self.DEFAULT_PROMPT

        # ── Step 1: Preprocess audio ──
        preprocessed_path = await self._preprocess(audio_path)
        transcribe_path = preprocessed_path or audio_path

        # ── Step 2: Transcribe ──
        result = await self._transcribe_with_best_engine(
            transcribe_path, language, effective_prompt,
        )

        # ── Step 3: Cleanup temp file ──
        if preprocessed_path and preprocessed_path != audio_path:
            try:
                os.unlink(preprocessed_path)
            except Exception:
                pass

        # ── Step 4: Post-process text ──
        if result["raw_text"] and not result["raw_text"].startswith("["):
            result["raw_text"] = self._clean_text(result["raw_text"])

        logger.info(f"Transcription complete: {len(result['raw_text'])} chars, "
                     f"{len(result.get('segments', []))} segments")

        return result

    async def _preprocess(self, audio_path: str) -> Optional[str]:
        """Preprocess audio in a thread pool to avoid blocking the event loop."""
        # Create a temp file for preprocessed output
        tmp = tempfile.NamedTemporaryFile(
            suffix=".wav", delete=False, dir=tempfile.gettempdir(),
        )
        tmp_path = tmp.name
        tmp.close()

        loop = asyncio.get_event_loop()
        success = await loop.run_in_executor(
            None, _preprocess_audio, audio_path, tmp_path,
        )

        if success and os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 1000:
            return tmp_path

        # Cleanup failed temp file
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        return None

    async def _transcribe_with_best_engine(
        self, audio_path: str, language: Optional[str], prompt: str,
    ) -> dict:
        """Try local Whisper first, fall back to OpenAI API."""

        # Try local faster-whisper (much better quality)
        if self._local_engine.is_available():
            try:
                logger.info(f"Using local faster-whisper ({self.settings.whisper_model_size} model)")
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,
                    self._local_engine.transcribe,
                    audio_path, language, prompt,
                )
                if result["raw_text"] and not result["raw_text"].startswith("["):
                    return result
                logger.warning("Local Whisper returned empty — trying API fallback")
            except Exception as e:
                logger.warning(f"Local Whisper failed: {e} — falling back to API")

        # Fallback: OpenAI Whisper API
        if self.settings.openai_api_key:
            logger.info("Using OpenAI Whisper API (fallback)")
            return await self._api_engine.transcribe(audio_path, language, prompt)

        return {
            "raw_text": "[No transcription engine available — "
                        "install faster-whisper or set OPENAI_API_KEY]",
            "language": "en",
            "segments": [],
        }

    @staticmethod
    def _clean_text(text: str) -> str:
        """Basic text cleanup — fix common Whisper artifacts."""
        # Remove excessive whitespace
        text = re.sub(r"\s+", " ", text).strip()

        # Remove repeated phrases (Whisper hallucination artifact)
        # e.g., "Thank you. Thank you. Thank you." -> "Thank you."
        text = re.sub(r"(\b.{10,50}?[.!?])\s*(?:\1\s*){2,}", r"\1", text)

        # Remove common Whisper hallucination fillers at the end
        hallucination_patterns = [
            r"\s*Thanks for watching[.!]*\s*$",
            r"\s*Thank you for watching[.!]*\s*$",
            r"\s*Please subscribe[.!]*\s*$",
            r"\s*Like and subscribe[.!]*\s*$",
            r"\s*See you in the next video[.!]*\s*$",
            r"\s*Bye bye[.!]*\s*$",
        ]
        for pattern in hallucination_patterns:
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)

        return text.strip()


# ═══════════════════════════════════════════════════════════════
#  Singleton
# ═══════════════════════════════════════════════════════════════

transcription_service = TranscriptionService()
