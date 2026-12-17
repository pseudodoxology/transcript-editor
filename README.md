# Transcript editor

Edit a podcast episode by its transcript. Select words to cut them, or attach a note, and hear the result straight away. The cuts are applied to the original recording afterwards, at the quietest point near each edge and with short crossfades, so the joins don't click.

It runs on your own computer: a small Python server and one web page, with nothing uploaded anywhere.

![The editor](screenshot.png)

## What it does

- A waveform of the whole episode and a zoomable close-up, with silences shaded
- The transcript, by speaker and with pauses marked, kept in step with playback. Click a word to jump there
- **Cut** words or a stretch of waveform, **shorten** a pause, **restore** what was cut, **note** something to fix later (a re-take, a sound effect, music)
- Playback skips the cuts, so you hear the edited episode as you go
- Undo and redo. Edits save as you work, to `edits.json` in the episode folder, with the previous version kept beside it
- Light and dark, following your system

## Needs

Python 3.9 or later, with `pip install -r requirements.txt` (numpy and soundfile), and a recent browser.

## Use

**1. A transcript with word times.** The editor needs `words.json`: a list of `[start, end, speaker, word]`, in seconds on the recording's own timeline:

```json
[[0.52, 0.81, "A", "Welcome"], [0.81, 0.95, "A", "back."], [1.60, 1.92, "B", "Thanks."]]
```

A speech-recognition tool that gives word timings and speakers will produce this with a little conversion. [WhisperX](https://github.com/m-bain/whisperX) is one.

**2. Prepare the episode.**

```sh
python prep.py episode.wav words.json my-episode
```

This writes a light preview of the audio, the waveform and `meta.json` into the folder `my-episode`. To show a title and speaker names, add them to `meta.json`:

```json
"title": "Episode 12", "speakers": {"A": "Ann", "B": "Bea", "X": "SFX"}
```

A speaker called SFX, Music or Sound is shown in italics, as effects.

**3. Edit.**

```sh
python server.py my-episode
```

Then open http://127.0.0.1:8790/. On Windows you can drop the episode folder on `Open editor.bat` instead.

| Key | |
|---|---|
| Space | play / pause |
| Delete | cut the selection |
| N | note on the selection, or at the playhead |
| R | restore the selection |
| S | shorten the selected pause to 0.3 s |
| A | play around the selection |
| Enter | play the selection |
| ← → | back / forward 3 s |
| P | skip cuts on / off |
| Ctrl+Z, Ctrl+Shift+Z | undo, redo |

Scroll the close-up to move along it, Ctrl+scroll to zoom.

**4. Apply the cuts.**

```sh
python apply_edits.py my-episode edited.wav
```

It writes `edited.wav` in the original's format, without touching the original, and `edited.words.json` with the words on the new timeline. It also lists the notes, which change nothing by themselves. To keep editing the new version:

```sh
python prep.py edited.wav edited.words.json my-episode-2
```

## Limits

- WAV and other formats that soundfile reads (FLAC, AIFF, OGG). MP3 needs converting first
- The server listens only on your own computer and is meant for one person at a time. A second tab on the same episode is stopped from overwriting newer edits
- Long episodes are fine: a 90-minute episode prepares in under a minute

## Licence

MIT
