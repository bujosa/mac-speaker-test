"""Check the generated audio without playing it or requiring a macOS voice."""

from __future__ import annotations

import sys
import tempfile
import unittest
import wave
from array import array
from pathlib import Path
from unittest.mock import patch

import speaker_test


def read_channels(path: Path) -> tuple[array[int], array[int]]:
    with wave.open(str(path), "rb") as wav:
        assert wav.getparams()[:3] == (2, 2, 48_000)
        samples = array("h", wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    return samples[::2], samples[1::2]


def frequency(samples: array[int]) -> float:
    """Measure complete cycles between the first and last upward zero crossings."""
    crossings = [i for i in range(1, len(samples)) if samples[i - 1] <= 0 < samples[i]]
    if len(crossings) < 2:
        raise AssertionError("No complete cycle found")
    return (len(crossings) - 1) * 48_000 / (crossings[-1] - crossings[0])


class SpeakerTest(unittest.TestCase):
    def test_tones_are_isolated_and_sweep_matches_on_both_channels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tones.wav"
            speaker_test.save_test(path, voice=False)
            left, right = read_channels(path)

        def section(track: array[int], start: float, seconds: float) -> array[int]:
            return track[round(start * 48_000) : round((start + seconds) * 48_000)]

        self.assertEqual(len(left), round(11.39 * 48_000))
        self.assertFalse(any(section(right, 0, 3.17)))
        self.assertFalse(any(section(left, 3.17, 2.82)))
        for index, expected in enumerate((165, 440, 1320)):
            a = section(left, 0.35 + index * 0.8, 0.67)
            b = section(right, 3.17 + index * 0.8, 0.67)
            self.assertEqual(a, b)
            self.assertAlmostEqual(
                frequency(section(a, 0.08, 0.5)), expected, delta=0.1
            )

        sweep = section(left, 5.99, 5)
        self.assertEqual(sweep, section(right, 5.99, 5))
        for t in (0.05, 2.5, 4.95):
            expected = 105 * (5200 / 105) ** (t / 5)
            self.assertAlmostEqual(
                frequency(section(sweep, t - 0.05, 0.1)), expected, delta=12
            )

    def test_english_prompts_follow_their_channels_without_playback(self) -> None:
        markers = {
            "Left speaker.": 9001,
            "Right speaker.": 9002,
            "Both speakers. Low to high.": 9003,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "spoken.wav"
            with (
                patch.object(sys, "argv", ["speaker_test.py", "--save", str(path)]),
                patch.object(
                    speaker_test, "speech", lambda text: array("h", [markers[text]])
                ),
                patch("subprocess.run") as run,
                patch("builtins.print"),
            ):
                speaker_test.main()
                run.assert_not_called()
            left, right = read_channels(path)
        self.assertEqual(
            [(a, b) for a, b in zip(left, right) if a > 9000 or b > 9000],
            [(9001, 0), (0, 9002), (9003, 9003)],
        )

    def test_playback_uses_a_temporary_wav(self) -> None:
        with (
            patch.object(sys, "argv", ["speaker_test.py", "--no-voice"]),
            patch("builtins.print"),
            patch("subprocess.run") as run,
        ):
            speaker_test.main()
            run.assert_called_once()
            player, path = run.call_args.args[0]
            self.assertEqual(player, "afplay")
            self.assertFalse(Path(path).exists())

    def test_save_preserves_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "existing.wav"
            path.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                speaker_test.save_test(path, voice=False)
            self.assertEqual(path.read_bytes(), b"original")
