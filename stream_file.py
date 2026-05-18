"""File-replay streaming with AssemblyAI u3-rt-pro.

Streams a local WAV file to the streaming endpoint at real-time pacing,
simulating a live call. Useful for repeatable voice-agent / agent-assist
evaluations without a microphone.

Input must be **16 kHz mono 16-bit PCM WAV**. To convert any other format:
    ffmpeg -i input.mp3 -ar 16000 -ac 1 -c:a pcm_s16le call.wav

Usage:
    python stream_file.py path/to/call.wav
"""

import argparse
import asyncio
import json
import os
import sys
import wave
from pathlib import Path
from urllib.parse import urlencode

import websockets
from dotenv import load_dotenv


SAMPLE_RATE = 16_000
CHUNK_MS = 50
CHUNK_FRAMES = int(SAMPLE_RATE * CHUNK_MS / 1000)  # 800 frames per 50ms


def build_url(api_key: str) -> str:
    params = {
        "speech_model": "u3-rt-pro",
        "sample_rate": SAMPLE_RATE,
        "encoding": "pcm_s16le",
        "format_turns": "true",
        "token": api_key,
    }
    return f"wss://streaming.assemblyai.com/v3/ws?{urlencode(params)}"


def open_and_validate(path: Path) -> wave.Wave_read:
    wf = wave.open(str(path), "rb")
    rate, ch, width = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
    if rate != SAMPLE_RATE or ch != 1 or width != 2:
        wf.close()
        sys.exit(
            f"Error: audio must be 16 kHz mono 16-bit PCM WAV. "
            f"Got {rate} Hz, {ch} channel(s), {width * 8}-bit.\n"
            "Convert with:\n"
            f"  ffmpeg -i {path.name} -ar 16000 -ac 1 -c:a pcm_s16le call.wav"
        )
    return wf


async def send_audio(ws, wf: wave.Wave_read) -> None:
    try:
        while True:
            chunk = wf.readframes(CHUNK_FRAMES)
            if not chunk:
                break
            await ws.send(chunk)
            await asyncio.sleep(CHUNK_MS / 1000)  # pace at real-time
    finally:
        try:
            await ws.send(json.dumps({"type": "Terminate"}))
        except websockets.ConnectionClosed:
            pass


async def receive_messages(ws) -> None:
    async for raw in ws:
        msg = json.loads(raw)
        msg_type = msg.get("type")

        if msg_type == "Begin":
            print(f"Session started: {msg.get('id')}\n")

        elif msg_type == "Turn":
            transcript = msg.get("transcript", "")
            if msg.get("end_of_turn"):
                print(f"\r{' ' * 100}\r[FINAL]   {transcript}")
            else:
                print(f"\r[partial] {transcript}", end="", flush=True)

        elif msg_type == "Termination":
            print("\nSession terminated.")
            return


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stream a 16 kHz mono 16-bit PCM WAV file to u3-rt-pro at real-time pacing."
    )
    parser.add_argument("audio", help="Path to a WAV file.")
    args = parser.parse_args()

    load_dotenv()
    api_key = os.environ.get("ASSEMBLYAI_API_KEY")
    if not api_key:
        sys.exit(
            "Error: ASSEMBLYAI_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )

    path = Path(args.audio).expanduser().resolve()
    if not path.is_file():
        sys.exit(f"Error: file not found: {path}")

    wf = open_and_validate(path)

    print(f"Streaming {path.name} to u3-rt-pro at real-time pacing...\n")

    try:
        async with websockets.connect(build_url(api_key)) as ws:
            await asyncio.gather(send_audio(ws, wf), receive_messages(ws))
    finally:
        wf.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
