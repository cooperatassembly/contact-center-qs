"""Live microphone streaming with AssemblyAI u3-rt-pro.

For voice-agent and agent-assist evaluations: speak into your mic and watch
partial transcripts update in real time, with final turns emitted on
punctuation-based end-of-turn detection.

Setup:
    macOS:  brew install portaudio
    Linux:  sudo apt install portaudio19-dev
    Then:   pip install -r requirements-mic.txt

Usage:
    python stream_mic.py
    (Ctrl+C to stop)
"""

import asyncio
import json
import os
import signal
import sys
from urllib.parse import urlencode

import pyaudio
import websockets
from dotenv import load_dotenv


SAMPLE_RATE = 16_000
CHANNELS = 1
SAMPLE_WIDTH_BYTES = 2  # 16-bit PCM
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


async def send_audio(ws, stream, stop_event: asyncio.Event) -> None:
    try:
        while not stop_event.is_set():
            data = await asyncio.to_thread(
                stream.read, CHUNK_FRAMES, exception_on_overflow=False
            )
            await ws.send(data)
    finally:
        try:
            await ws.send(json.dumps({"type": "Terminate"}))
        except websockets.ConnectionClosed:
            pass


async def receive_messages(ws, stop_event: asyncio.Event) -> None:
    async for raw in ws:
        msg = json.loads(raw)
        msg_type = msg.get("type")

        if msg_type == "Begin":
            print(f"Session started: {msg.get('id')}\n")

        elif msg_type == "Turn":
            transcript = msg.get("transcript", "")
            if msg.get("end_of_turn"):
                # Clear the partial line and print the final turn
                print(f"\r{' ' * 100}\r[FINAL]   {transcript}")
            else:
                print(f"\r[partial] {transcript}", end="", flush=True)

        elif msg_type == "Termination":
            print("\nSession terminated.")
            stop_event.set()
            return


async def main() -> None:
    load_dotenv()
    api_key = os.environ.get("ASSEMBLYAI_API_KEY")
    if not api_key:
        sys.exit(
            "Error: ASSEMBLYAI_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )

    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=pyaudio.paInt16,
        channels=CHANNELS,
        rate=SAMPLE_RATE,
        input=True,
        frames_per_buffer=CHUNK_FRAMES,
    )

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_event.set)

    print("Connecting to u3-rt-pro...")
    print("Speak into your microphone. Ctrl+C to stop.\n")

    try:
        async with websockets.connect(build_url(api_key)) as ws:
            await asyncio.gather(
                send_audio(ws, stream, stop_event),
                receive_messages(ws, stop_event),
            )
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
