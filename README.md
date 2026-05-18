# Contact Center STT Demo (AssemblyAI)

A minimal repo for testing AssemblyAI on contact-center call recordings in a few clicks. Two demos in one repo:

- **Batch transcription** (`transcribe.py`) — Universal-3 Pro with Universal-2 fallback, speaker diarization, and PII text redaction across 40+ policy categories.
- **Streaming transcription** (`stream_mic.py`, `stream_file.py`) — u3-rt-pro for voice-agent and agent-assist evaluations: live partials, punctuation-based turn detection, real-time pacing.

## Batch transcription

### Quick start

```bash
# 1. Clone and enter the repo
git clone <repo-url> contact-center-stt-demo
cd contact-center-stt-demo

# 2. Install dependencies (Python 3.9+)
pip install -r requirements.txt

# 3. Add your API key
cp .env.example .env
# Then open .env and paste your key from https://www.assemblyai.com/dashboard/api-keys

# 4. Run it against any local audio file or public URL
python transcribe.py path/to/your-call.wav
python transcribe.py https://example.com/sample-call.mp3
```

You'll see:

1. The fully-redacted transcript text.
2. A speaker-labeled breakdown of each turn with timestamps.
3. A `<input>.json` file written alongside the audio with the full API response (word-level timestamps, confidence scores, per-utterance speaker IDs, etc.).

### Example output

```
============================================================
REDACTED TRANSCRIPT
============================================================
Thank you for calling Acme Support, this is [PERSON_NAME] speaking,
how can I help you today? Hi [PERSON_NAME], my name is [PERSON_NAME]
and I'm calling about a charge on my card ending in [CREDIT_CARD_NUMBER]...

============================================================
SPEAKER-LABELED UTTERANCES (14 turns)
============================================================
[  0.4s] Speaker A: Thank you for calling Acme Support...
[  6.1s] Speaker B: Hi, my name is [PERSON_NAME] and I'm calling about...
...
```

### Configuration

All settings live at the top of [`transcribe.py`](transcribe.py). Common tweaks:

| What you want | How |
|---|---|
| Redact fewer categories (e.g. drop `date`/`time`/`location`) | Edit the `PII_POLICIES` list |
| Show hashed PII instead of entity labels | Change `redact_pii_sub="entity_name"` to `"hash"` |
| Also produce a beeped audio file | Add `redact_pii_audio=True` to the config |
| Force a specific language | Add `language_code="es"` to the config |
| Boost domain vocabulary (product names, etc.) | Add `keyterms_prompt=["..."]` to the config (Universal-3 Pro only, up to 1000 terms) |

The full PII policy list is [documented here](https://www.assemblyai.com/docs/guardrails/redact-pii-from-transcripts).

## Streaming (voice agent / agent assist)

For real-time use cases — voice agents that need to respond mid-call, or agent-assist tools that surface info to a human rep as the caller speaks — use the streaming demos. Both scripts use **u3-rt-pro**, AssemblyAI's streaming Universal-3 Pro variant with punctuation-based turn detection and ~300ms median latency.

### Option A — Microphone (live demo)

Best for showing the model to a prospect in real time. Requires `portaudio` at the system level.

```bash
# macOS
brew install portaudio

# Debian / Ubuntu
sudo apt install portaudio19-dev

# Then install the extra Python dep
pip install -r requirements-mic.txt

# Run it
python stream_mic.py
```

Speak into your mic. You'll see `[partial]` lines update live, and a `[FINAL]` line whenever the model detects end-of-turn (typically on `.`, `?`, or `!`). Ctrl+C to stop.

### Option B — File replay (no system deps)

Streams a pre-recorded WAV file at real-time pacing — useful for repeatable demos, regression checks, or environments where mic access isn't easy.

```bash
# Convert any source file to the required format first (one-time):
ffmpeg -i your-call.mp3 -ar 16000 -ac 1 -c:a pcm_s16le call.wav

python stream_file.py call.wav
```

Input must be **16 kHz mono 16-bit PCM WAV**. The script validates this on startup and prints an `ffmpeg` command if the format is wrong.

### Example output (both scripts)

```
Session started: 7a9e8c4b-3f...

[partial] thanks for calling acme
[partial] thanks for calling acme support this is
[FINAL]   Thanks for calling Acme Support, this is Jordan speaking.
[partial] hi jordan im
[FINAL]   Hi Jordan, I'm calling about a charge on my card.
```

### Customization

Both streaming scripts hit `wss://streaming.assemblyai.com/v3/ws` with these query params:

| Param | Value | Notes |
|---|---|---|
| `speech_model` | `u3-rt-pro` | Universal-3 Pro streaming. 6 languages: en, es, de, fr, pt, it. |
| `sample_rate` | `16000` | Recommended balance of quality and bandwidth. |
| `encoding` | `pcm_s16le` | Raw 16-bit little-endian PCM. |
| `format_turns` | `true` | Punctuation, casing, and inverse text normalization (dates, phone numbers, etc.) in final turns. |

To add streaming PII redaction, append `&redact_pii=true&redact_pii_policies=person_name,phone_number,email_address,credit_card_number,us_social_security_number&redact_pii_sub=entity_name` to the URL in `build_url()`. Note: streaming PII redaction applies to **final turns only** and automatically disables partials so unredacted text never reaches the client.

For prompting or keyterms boosting, add a `prompt=...` or `keyterms_prompt=...` parameter (mutually exclusive — pick one). u3-rt-pro supports both.

## Notes

- **"All PII" is broad.** This demo enables every supported policy, including `date`, `time`, `money_amount`, `duration`, and `location` — these will get redacted even in normal conversation. For QA reviews where you only care about contact info, trim `PII_POLICIES` down to `person_name`, `phone_number`, `email_address`, `credit_card_number`, `us_social_security_number`, and `date_of_birth`.
- **PII redaction only affects the `text` property.** Other features (entity detection, sentiment, etc.) can still surface sensitive data in their outputs.
- **Universal-3 Pro languages:** English, Spanish, German, French, Portuguese, Italian. For other languages the request automatically falls back to Universal-2 (99 languages).
- **Audio file size:** the SDK handles uploads automatically — no need for a separate upload step.
