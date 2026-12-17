"""Apply the cuts saved by the transcript editor.

    python apply_edits.py EPISODE_DIR OUT.wav

Reads EPISODE_DIR/meta.json (its "source" is the WAV the edits refer to), edits.json and
words.json. Each cut edge is moved to the quietest 5 ms within a small window that does not
reach into a kept word; joins get a 15 ms linear crossfade (which cannot raise the peak level).
Writes OUT.wav (same format as the source), OUT.words.json (the kept words on the new timeline,
for prep.py) and prints the notes, which are for whoever finishes the edit (sound effects, music, re-takes): they change nothing by themselves.
"""
import sys, os, json
import numpy as np, soundfile as sf

ep, out = sys.argv[1], sys.argv[2]
meta = json.load(open(os.path.join(ep, 'meta.json'), encoding='utf-8'))
edits = json.load(open(os.path.join(ep, 'edits.json'), encoding='utf-8'))
words = json.load(open(os.path.join(ep, 'words.json'), encoding='utf-8'))
info = sf.info(meta['source'])
x, SR = sf.read(meta['source'], dtype='float32', always_2d=True)
N = len(x)
F = int(0.005 * SR)
m = np.abs(x).mean(1)
nf = N // F
e = np.sqrt((m[:nf * F].reshape(nf, F) ** 2).mean(1))

def quiet(lo, hi, target):
    a, b = max(0, int(lo / 0.005)), min(nf - 1, int(hi / 0.005))
    if b <= a:
        return target
    k = np.arange(a, b + 1)
    cost = 20 * np.log10(e[a:b + 1] + 1e-9) + np.abs(k * 0.005 - target) * 20   # quiet, then near the mark
    return (a + int(np.argmin(cost))) * 0.005 + 0.0025

cuts = sorted((c['a'], c['b']) for c in edits.get('cuts', []))
merged = []
for a, b in cuts:
    if merged and a <= merged[-1][1] + 0.01:
        merged[-1][1] = max(merged[-1][1], b)
    else:
        merged.append([a, b])

def kept_word(w, a, b):
    mid = (w[0] + w[1]) / 2
    return not (a <= mid < b)

final = []
for a, b in merged:
    prev_end = max([w[1] for w in words if w[1] <= a + 0.05 and kept_word(w, a, b) and w[3] and w[2] != 'X'] or [0])
    next_start = min([w[0] for w in words if w[0] >= b - 0.05 and kept_word(w, a, b) and w[2] != 'X'] or [N / SR])
    a2 = quiet(max(prev_end, a - 0.10), min(a + 0.04, b), a)
    b2 = quiet(max(b - 0.04, a2 + 0.01), min(next_start, b + 0.10), b)
    final.append((a2, b2))

XF = int(0.015 * SR)
keeps, pos = [], 0.0
for a, b in final:
    keeps.append((pos, a)); pos = b
keeps.append((pos, N / SR))
keeps = [(a, b) for a, b in keeps if b - a > 0.04]
total = sum(int(b * SR) - int(a * SR) for a, b in keeps) - XF * (len(keeps) - 1)
y = np.zeros((total, x.shape[1]), np.float32)
ramp = np.linspace(0, 1, XF, dtype=np.float32)[:, None]
p0, shift = 0, []
for k, (a, b) in enumerate(keeps):
    seg = x[int(a * SR):int(b * SR)].copy()
    if k > 0:
        seg[:XF] *= ramp
    if k < len(keeps) - 1:
        seg[-XF:] *= ramp[::-1]
    y[p0:p0 + len(seg)] += seg
    shift.append((a, b, p0 / SR - a))
    p0 += len(seg) - XF
sf.write(out, y, SR, subtype=info.subtype)

new_words = []
for w in words:
    mid = (w[0] + w[1]) / 2
    for a, b, d in shift:
        if a <= mid < b:
            new_words.append([round(w[0] + d, 3), round(w[1] + d, 3), w[2], w[3]]); break
json.dump(new_words, open(os.path.splitext(out)[0] + '.words.json', 'w'))

print(f'{len(final)} cuts applied, {sum(b - a for a, b in final):.1f} s removed: '
      f'{N / SR / 60:.2f} min -> {len(y) / SR / 60:.2f} min; peak {20 * np.log10(np.abs(y).max() + 1e-9):.2f} dBFS')
for (a, b), (a2, b2) in zip(merged, final):
    print(f'  cut {a:9.2f}-{b:9.2f}  ->  {a2:9.3f}-{b2:9.3f}')
notes = edits.get('notes', [])
if notes:
    print(f'\n{len(notes)} notes (times on the source timeline):')
    for n in notes:
        print(f"  {n['a']:9.2f}-{n['b']:9.2f}  {n.get('text', '')!r}  on: {n.get('quote', '')[:120]!r}")
