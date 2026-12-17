"""Prepare an episode for the transcript editor.

    python prep.py MASTER.wav WORDS.json OUTDIR

WORDS.json is a list of [start, end, speaker, text] on MASTER's timeline.
Writes into OUTDIR: preview.wav (mono 16-bit, for the browser), peaks.bin
(200 frames a second: uint8 peak, uint8 rms, both on a dB scale), meta.json,
and copies the words in.
"""
import sys, os, json, shutil
import numpy as np, soundfile as sf

src, words, outdir = sys.argv[1:4]
os.makedirs(outdir, exist_ok=True)
info = sf.info(src)
SR = info.samplerate
FPS = 200
hop = SR // FPS
peaks, rms = [], []
with sf.SoundFile(os.path.join(outdir, 'preview.wav'), 'w', SR, 1, 'PCM_16') as out:
    for block in sf.blocks(src, blocksize=hop * FPS * 30, dtype='float32', always_2d=True):
        m = block.mean(1)
        out.write(m)
        n = len(m) // hop
        if n == 0:
            continue
        f = block[:n * hop].reshape(n, hop, -1)
        peaks.append(np.abs(f).max((1, 2)))
        rms.append(np.sqrt((f ** 2).mean((1, 2))))
pk, rm = np.concatenate(peaks), np.concatenate(rms)
def to8(x):   # -60 dBFS .. 0 dBFS -> 0..255
    db = 20 * np.log10(x + 1e-9)
    return np.clip((db + 60) / 60 * 255, 0, 255).astype(np.uint8)
np.stack([to8(pk), to8(rm)], 1).tofile(os.path.join(outdir, 'peaks.bin'))
if os.path.abspath(words) != os.path.abspath(os.path.join(outdir, 'words.json')):
    shutil.copy(words, os.path.join(outdir, 'words.json'))
mf = os.path.join(outdir, 'meta.json')
old = json.load(open(mf, encoding='utf-8')) if os.path.exists(mf) else {}      # a title and speaker names added by hand are kept
json.dump({'source': os.path.abspath(src), 'sr': SR, 'fps': FPS, 'frames': int(len(pk)), 'duration': info.frames / SR,
           **{k: old[k] for k in ('title', 'speakers') if k in old}}, open(mf, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('frames', len(pk), 'duration', info.frames / SR)
