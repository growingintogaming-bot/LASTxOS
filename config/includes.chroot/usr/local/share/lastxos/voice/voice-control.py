#!/usr/bin/env python3
"""LASTxOS Voice Control — speak to the agent, it listens and acts.

Uses local Whisper for speech recognition and espeak/piper for text-to-speech.
All voice processing happens on this machine.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def whisper_available():
    return shutil.which("whisper") is not None or shutil.which("whisper-cpp") is not None


def tts_available():
    return any(shutil.which(t) for t in ["espeak", "espeak-ng", "piper", "say"])


def speak(text):
    """Convert text to speech and play it."""
    for tool in ["piper", "espeak-ng", "espeak"]:
        if shutil.which(tool):
            if tool == "piper":
                subprocess.run(
                    ["piper", "--model", "en_US-lessac-medium", "--output_file", "/tmp/voice.wav"],
                    input=text.encode(), capture_output=True, timeout=30,
                )
                subprocess.run(["aplay", "/tmp/voice.wav"], capture_output=True)
            else:
                subprocess.run([tool, text], capture_output=True, timeout=30)
            return True
    return False


def listen(duration=5):
    """Record audio and transcribe with Whisper."""
    if not shutil.which("arecord"):
        return None

    tmp = tempfile.mktemp(suffix=".wav")
    try:
        # Record audio
        subprocess.run(
            ["arecord", "-f", "cd", "-t", "wav", "-d", str(duration), tmp],
            capture_output=True, timeout=duration + 5,
        )

        # Transcribe with Whisper
        for tool in ["whisper", "whisper-cpp"]:
            if shutil.which(tool):
                if tool == "whisper":
                    r = subprocess.run(
                        ["whisper", tmp, "--model", "base", "--language", "en",
                         "--output_format", "txt", "--output_dir", "/tmp"],
                        capture_output=True, text=True, timeout=60,
                    )
                    txt_file = Path(tmp).with_suffix(".txt")
                    if txt_file.exists():
                        return txt_file.read_text().strip()
                else:
                    r = subprocess.run(
                        ["whisper-cpp", "-m", "models/ggml-base.en.bin", "-f", tmp, "-nt"],
                        capture_output=True, text=True, timeout=60,
                    )
                    return r.stdout.strip()
        return None
    except Exception:
        return None
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def install_voice():
    """Install voice recognition and TTS."""
    print("Installing voice tools...")
    subprocess.run(["apt-get", "install", "-y", "espeak-ng", "whisper-cpp", "alsa-utils"],
                   capture_output=True, timeout=120)
    return whisper_available() and tts_available()


def voice_loop(agent_callback=None, passphrase=""):
    """Main voice control loop: listen → authenticate → process → speak."""
    print("Voice control active. Say 'stop' to quit.")
    speak("Voice control ready. How can I help?")

    # Optional passphrase authentication
    authenticated = not passphrase
    if passphrase and not authenticated:
        speak("Please say the passphrase to begin.")
        auth_text = listen()
        if auth_text and passphrase.lower() in auth_text.lower():
            authenticated = True
            speak("Authentication successful.")
        else:
            speak("Authentication failed. Voice control disabled.")
            return

    while True:
        print("\nListening...")
        text = listen()
        if not text:
            speak("I didn't catch that. Please try again.")
            continue

        print(f"Heard: {text}")

        if "stop" in text.lower() or "quit" in text.lower() or "goodbye" in text.lower():
            speak("Goodbye.")
            break

        if agent_callback:
            response = agent_callback(text)
            if response:
                print(f"Agent: {response}")
                speak(response[:200])
        else:
            speak(f"You said: {text}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "speak":
        speak(" ".join(sys.argv[2:]))
    elif len(sys.argv) > 1 and sys.argv[1] == "listen":
        text = listen()
        print(text or "No speech detected")
    elif len(sys.argv) > 1 and sys.argv[1] == "install":
        install_voice()
    elif len(sys.argv) > 1 and sys.argv[1] == "loop":
        voice_loop()
    else:
        print("Usage: lastxos-voice {speak <text>|listen|install|loop}")
