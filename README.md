# Mac Speaker Test

Listen for rattling, buzzing, or a difference in volume between your Mac’s
left and right speakers. The test takes about 15 seconds. English voice
prompts identify each channel.

## Run the test

Use macOS with Python 3.10 or newer. The script uses the standard library
and the built-in `say` and `afplay` commands. No packages to install.

1. In System Settings → Sound → Output, select the speakers you want to test.
2. Start at low volume. If you want to compare channels, turn off mono audio
   and center the balance.
3. From the folder containing `speaker_test.py`, run the command below.

```sh
python3 speaker_test.py
```

Press **Ctrl+C** to stop. The script uses the current output device and leaves
the system volume unchanged. It never accesses the microphone.

## What to listen for

| Prompt | Sound | What to check |
| --- | --- | --- |
| Left speaker | 165, 440, and 1,320 Hz on the left | Listen for clear, steady tones. |
| Right speaker | The same tones on the right | Compare the volume and clarity with the left side. |
| Both speakers | A five-second sweep from 105 to 5,200 Hz | Listen for a buzz or rattle that appears at a particular pitch. |

Some pitches may sound louder than others. If you hear a rattle, try again
at a lower volume and move loose objects away from the Mac. This is a
listening check. It cannot diagnose hardware damage.

## Other ways to run it

Skip the prompts if the English Samantha voice is unavailable.

```sh
python3 speaker_test.py --no-voice
```

Save a 48 kHz, 16-bit stereo WAV without playing it. Pick a new filename
each time to protect existing files.

```sh
python3 speaker_test.py --save speaker-test.wav
```

Combine `--save` with `--no-voice` to export just the tones and sweep.

## Tests

Run the automated checks without producing sound.

```sh
python3 -m unittest -v
```
