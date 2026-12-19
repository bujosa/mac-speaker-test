"""Play a short stereo speaker check or save it as a WAV file."""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
import tempfile
import wave
from array import array
from pathlib import Path

RATE = 48_000


def silence(seconds: float, channels: int = 1) -> array[int]:
    return array("h", [0]) * (round(RATE * seconds) * channels)


def tone(start: int, end: int, seconds: float, peak: int) -> array[int]:
    """Generate a fixed tone or a logarithmic sweep with 45 ms fades."""
    samples = silence(seconds)
    last = len(samples) - 1
    fade = RATE * 0.045
    phase = 0.0
    for i in range(len(samples)):
        frequency = start * (end / start) ** (i / last)
        phase += math.tau * frequency / RATE
        envelope = math.sin(math.pi / 2 * min(1.0, i / fade, (last - i) / fade)) ** 2
        # Reduce the level at higher frequencies to soften the treble.
        level = peak * min(1.0, (440 / frequency) ** 0.33)
        samples[i] = int(math.sin(phase) * envelope * level)
    return samples


def speech(text: str) -> array[int]:
    """Render an English prompt locally without sending it to the speakers."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "prompt.wav"
        subprocess.run(
            [
                "say",
                "-v",
                "Samantha",
                "-r",
                "162",
                "-o",
                str(path),
                "--file-format=WAVE",
                f"--data-format=LEI16@{RATE}",
                text,
            ],
            check=True,
        )
        with wave.open(str(path), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (
                1,
                2,
                RATE,
            ):
                raise ValueError("Unexpected speech format. Try --no-voice.")
            samples = array("h", wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    peak = max(map(abs, samples), default=0)
    if not peak:
        raise ValueError("Silent speech prompt. Try --no-voice.")
    return array("h", (int(sample * 8200 / peak) for sample in samples))


def render(voice: bool) -> array[int]:
    """Interleave the left and right tracks as signed 16-bit PCM."""

    def prompt(text: str) -> array[int]:
        return speech(text) + silence(0.15) if voice else array("h")

    tones = array("h")
    for frequency in (165, 440, 1320):
        tones += tone(frequency, frequency, 0.67, 3600) + silence(0.13)

    left = prompt("Left speaker.") + tones
    right = prompt("Right speaker.") + tones
    both = prompt("Both speakers. Low to high.") + tone(105, 5200, 5.0, 2500)

    stereo = silence(0.35, channels=2)
    for channel, samples in enumerate((left, right)):
        block = array("h", [0]) * (2 * len(samples))
        block[channel::2] = samples
        stereo += block + silence(0.42, channels=2)
    center = array("h", [0]) * (2 * len(both))
    center[::2] = center[1::2] = both
    stereo += center + silence(0.4, channels=2)
    if sys.byteorder != "little":
        stereo.byteswap()
    return stereo


def save_test(path: Path, voice: bool) -> None:
    samples = render(voice)
    with path.open("xb") as output, wave.open(output, "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(samples.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--save", type=Path, metavar="FILE", help="Save a new WAV without playback."
    )
    parser.add_argument(
        "--no-voice", action="store_true", help="Skip the English voice prompts."
    )
    args = parser.parse_args()
    try:
        if args.save:
            save_test(args.save, not args.no_voice)
            print(f"Saved {args.save}")
            return
        print(
            "Check your output device and start at low volume. Press Ctrl+C to stop.",
            flush=True,
        )
        print(
            "Left speaker, right speaker, then both speakers from low to high.",
            flush=True,
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "speaker-test.wav"
            save_test(path, not args.no_voice)
            subprocess.run(["afplay", str(path)], check=True)
    except FileExistsError:
        parser.exit(1, f"File already exists: {args.save}. Choose a new name.\n")
    except (
        OSError,
        subprocess.CalledProcessError,
        ValueError,
        wave.Error,
        EOFError,
    ) as exc:
        parser.exit(1, f"Speaker test failed: {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "\nStopped.\n")


if __name__ == "__main__":
    main()
