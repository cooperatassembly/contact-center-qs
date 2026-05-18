# Contact Center STT Demo (AssemblyAI)

A minimal repo for testing AssemblyAI on contact-center call recordings in a few clicks. Configured with:

- **Universal-3 Pro** — AssemblyAI's highest-accuracy English/Spanish/German/French/Portuguese/Italian model, with automatic fallback to **Universal-2** for any other language.
- **Speaker diarization** — separates agent and caller turns.
- **PII text redaction** — names, phone numbers, credit cards, SSNs, DOBs, and 40+ other policy categories replaced with entity labels (e.g. `[PERSON_NAME]`, `[CREDIT_CARD_NUMBER]`).

## Quick start

```bash
# 1. Clone and enter the repo
git clone <repo-url> contact-center-stt-demo
cd contact-center-stt-demo

# 2. Install dependencies (Python 3.9+)
pip install -r requirements.txt

# 3. Add your API key
cp .env.example .env
# Then open .env and paste your key from [https://www.assemblyai.com/dashboard/api-keys]

# 4. Run it against any local audio file or public URL
python transcribe.py path/to/your-call.wav
python transcribe.py https://example.com/sample-call.mp3
```

You'll see:

1. The fully-redacted transcript text.
2. A speaker-labeled breakdown of each turn with timestamps.
3. A `<input>.json` file written alongside the audio with the full API response (word-level timestamps, confidence scores, per-utterance speaker IDs, etc.).

## Example output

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

## Configuration

All settings live at the top of [`transcribe.py`](transcribe.py). Common tweaks:

| What you want | How |
|---|---|
| Redact fewer categories (e.g. drop `date`/`time`/`location`) | Edit the `PII_POLICIES` list |
| Show hashed PII instead of entity labels | Change `redact_pii_sub="entity_name"` to `"hash"` |
| Also produce a beeped audio file | Add `redact_pii_audio=True` to the config |
| Force a specific language | Add `language_code="es"` to the config |
| Boost domain vocabulary (product names, etc.) | Add `keyterms_prompt=["..."]` to the config (Universal-3 Pro only, up to 1000 terms) |

The full PII policy list is [documented here](https://www.assemblyai.com/docs/guardrails/redact-pii-from-transcripts).

## Notes

- **"All PII" is broad.** This demo enables every supported policy, including `date`, `time`, `money_amount`, `duration`, and `location` — these will get redacted even in normal conversation. For QA reviews where you only care about contact info, trim `PII_POLICIES` down to `person_name`, `phone_number`, `email_address`, `credit_card_number`, `us_social_security_number`, and `date_of_birth`.
- **PII redaction only affects the `text` property.** Other features (entity detection, sentiment, etc.) can still surface sensitive data in their outputs.
- **Universal-3 Pro languages:** English, Spanish, German, French, Portuguese, Italian. For other languages the request automatically falls back to Universal-2 (99 languages).
- **Audio file size:** the SDK handles uploads automatically — no need for a separate upload step.
