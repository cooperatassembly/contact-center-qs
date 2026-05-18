"""Transcribe a contact-center call with AssemblyAI.

Uses Universal-3 Pro (with Universal-2 fallback), speaker diarization,
and PII text redaction tuned for contact-center workflows.

Usage:
    python transcribe.py path/to/call.wav
    python transcribe.py path/to/call.mp3 --out result.json
"""

import argparse
import json
import os
import sys
from pathlib import Path

import assemblyai as aai
from dotenv import load_dotenv


# Full set of PII policies supported by AssemblyAI.
# Trim this list if "all" is too aggressive for your audio
# (e.g. drop `date`, `time`, `money_amount`, `duration`, `location`
# if they show up in normal conversation and you don't want them redacted).
PII_POLICIES = [
    "account_number",
    "banking_information",
    "blood_type",
    "credit_card_cvv",
    "credit_card_expiration",
    "credit_card_number",
    "date",
    "date_interval",
    "date_of_birth",
    "drivers_license",
    "drug",
    "duration",
    "email_address",
    "event",
    "filename",
    "gender_sexuality",
    "healthcare_number",
    "injury",
    "ip_address",
    "language",
    "location",
    "marital_status",
    "medical_condition",
    "medical_process",
    "money_amount",
    "nationality",
    "number_sequence",
    "occupation",
    "organization",
    "passport_number",
    "password",
    "person_age",
    "person_name",
    "phone_number",
    "physical_attribute",
    "political_affiliation",
    "religion",
    "statistics",
    "time",
    "url",
    "us_social_security_number",
    "username",
    "vehicle_id",
    "zodiac_sign",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Transcribe a contact-center call with diarization and PII redaction."
    )
    parser.add_argument(
        "audio",
        help="Path to a local audio file (wav/mp3/m4a/flac/etc.) or a public URL.",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Optional path to write the full JSON response. Defaults to <audio>.json next to the input.",
    )
    return parser.parse_args()


def resolve_audio(audio_arg: str) -> str:
    if audio_arg.startswith(("http://", "https://")):
        return audio_arg
    path = Path(audio_arg).expanduser().resolve()
    if not path.is_file():
        sys.exit(f"Error: audio file not found: {path}")
    return str(path)


def main() -> None:
    load_dotenv()
    api_key = os.environ.get("ASSEMBLYAI_API_KEY")
    if not api_key:
        sys.exit(
            "Error: ASSEMBLYAI_API_KEY is not set. "
            "Copy .env.example to .env and add your key, or export it in your shell."
        )
    aai.settings.api_key = api_key

    args = parse_args()
    audio_source = resolve_audio(args.audio)

    config = aai.TranscriptionConfig(
        speech_models=["universal-3-pro", "universal-2"],
        speaker_labels=True,
        redact_pii=True,
        redact_pii_policies=PII_POLICIES,
        redact_pii_sub="entity_name",
    )

    print(f"Transcribing: {audio_source}")
    print("Model: universal-3-pro (fallback: universal-2)")
    print("Features: speaker diarization, PII text redaction")
    print()

    transcriber = aai.Transcriber(config=config)
    transcript = transcriber.transcribe(audio_source)

    if transcript.status == aai.TranscriptStatus.error:
        sys.exit(f"Transcription failed: {transcript.error}")

    print("=" * 60)
    print("REDACTED TRANSCRIPT")
    print("=" * 60)
    print(transcript.text)
    print()

    if transcript.utterances:
        print("=" * 60)
        print(f"SPEAKER-LABELED UTTERANCES ({len(transcript.utterances)} turns)")
        print("=" * 60)
        for u in transcript.utterances:
            start_s = u.start / 1000
            print(f"[{start_s:6.1f}s] Speaker {u.speaker}: {u.text}")
        print()

    out_path = (
        Path(args.out)
        if args.out
        else Path(args.audio).with_suffix(".json")
        if not args.audio.startswith(("http://", "https://"))
        else Path("transcript.json")
    )
    out_path.write_text(json.dumps(transcript.json_response, indent=2))
    print(f"Full JSON response written to: {out_path}")


if __name__ == "__main__":
    main()
