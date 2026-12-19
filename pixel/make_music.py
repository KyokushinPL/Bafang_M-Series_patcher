#!/usr/bin/env python3
"""Write pixel/music.pcmz: the pixel look's background music, an original synthwave loop.

Usage:
  python3 pixel/make_music.py [copy.wav]

Needs numpy (the app itself only decodes and plays the file). Everything is composed and
synthesised here: A minor at 100 BPM, 16 bars (about 38 s), chords Am F C G three times
and Am F C E at the end (the E leads back into the loop's start). Bars 1-8 are pad,
rolling octave bass, a pulse arpeggio and drums; bars 9-16 add a lead melody. The reverb
and echo tails of the last bar are folded onto the start, so the loop has no seam.

The 16-bit track is stored losslessly in 78 % of a WAV's size (zlib alone can't shrink
sound): a 10-byte header b"PCMZ", sample rate (uint16 LE) and sample count (uint32 LE),
then one zlib stream holding each sample's second difference (x[i] - 2 x[i-1] + x[i-2],
mod 2^16) as its low bytes, then its high bytes. pixeltheme.load_music decodes it back to
exactly these samples. A copy.wav argument also writes the track as a WAV.
"""
import os
import sys
import wave
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 22050
BPM = 100
BEAT = 60.0 / BPM
BAR = 4 * BEAT
BARS = 16
LENGTH = int(round(BARS * BAR * SR))
TAIL = int(3.0 * SR)
RNG = np.random.default_rng(1986)

# chord per bar: (bass root, pad notes, arpeggio notes), MIDI numbers
AM = (33, (45, 57, 60, 64), (69, 72, 76, 81))
F = (29, (41, 57, 60, 65), (65, 69, 72, 77))
C = (36, (48, 55, 60, 64), (67, 72, 76, 79))
G = (31, (43, 55, 59, 62), (67, 71, 74, 79))
E = (28, (40, 56, 59, 64), (68, 71, 76, 80))
CHORDS = [AM, F, C, G] * 3 + [AM, F, C, E]
# lead melody, bars 9-16: (bar, beat, length in beats, note)
LEAD = [(8, 0, 1.5, 76), (8, 1.5, .5, 74), (8, 2, 1, 72), (8, 3, .5, 71), (8, 3.5, .5, 72),
        (9, 0, 2.5, 69), (9, 2.5, .5, 72), (9, 3, 1, 77),
        (10, 0, 1.5, 76), (10, 1.5, .5, 79), (10, 2, 1, 76), (10, 3, 1, 74),
        (11, 0, 1.5, 74), (11, 1.5, .5, 71), (11, 2, 2, 67),
        (12, 0, 1.5, 76), (12, 1.5, .5, 74), (12, 2, 1, 72), (12, 3, .5, 76), (12, 3.5, .5, 81),
        (13, 0, 1.5, 81), (13, 1.5, .5, 79), (13, 2, 1, 77), (13, 3, 1, 76),
        (14, 0, 1, 76), (14, 1, 1, 74), (14, 2, 1.5, 72), (14, 3.5, .5, 71),
        (15, 0, 2, 71), (15, 2, 1, 68), (15, 3, 1, 71)]


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12.0)


def at(bar, beat=0.0):
    return int(round((bar * BAR + beat * BEAT) * SR))


# ---------- oscillators (PolyBLEP, so the high notes don't alias) ----------
def _blep(t, dt):
    out = np.zeros_like(t)
    m = t < dt
    x = t[m] / dt[m]
    out[m] = x + x - x * x - 1
    m = t > 1 - dt
    x = (t[m] - 1) / dt[m]
    out[m] = x * x + x + x + 1
    return out


def _phase(freq, n):
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    dt = f / SR
    return np.cumsum(dt) % 1.0, dt


def saw(freq, n, detune=0.0):
    t, dt = _phase(np.asarray(freq) * 2 ** (detune / 1200), n)
    return 2 * t - 1 - _blep(t, dt)


def pulse(freq, n, duty=0.25):
    t, dt = _phase(freq, n)
    t2 = (t + duty) % 1.0
    return (2 * t - 1 - _blep(t, dt)) - (2 * t2 - 1 - _blep(t2, dt))


def lowpass(x, cutoff, order=2):
    """Zero-phase Butterworth-shaped lowpass in the frequency domain."""
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(spec / np.sqrt(1 + (f / cutoff) ** (2 * order)), len(x))


def highpass(x, cutoff, order=2):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    with np.errstate(divide="ignore"):
        h = 1 / np.sqrt(1 + (cutoff / np.maximum(f, 1e-9)) ** (2 * order))
    return np.fft.irfft(spec * h, len(x))


def adsr(n, a, d, s, r, gate):
    """Envelope of n samples: attack, decay to sustain, release after `gate` samples."""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    g = gate / SR
    e_at_gate = s + (1 - s) * np.exp(-(g - a) / max(d, 1e-6)) if g > a else g / max(a, 1e-6)
    rel = e_at_gate * np.exp(-(t - g) / max(r, 1e-6))
    return np.where(t < g, e, rel)


def add(track, start, sound, edges=True):
    """Mix `sound` into `track` at sample `start`; tonal notes get 2 ms / 8 ms ramps at their
    ends so no note clicks."""
    if edges:
        sound = sound.copy()
        a, b = min(len(sound), int(0.002 * SR)), min(len(sound), int(0.008 * SR))
        sound[:a] *= np.linspace(0, 1, a, endpoint=False)
        sound[len(sound) - b:] *= np.linspace(1, 0, b)
    end = min(len(track), start + len(sound))
    if end > start:
        track[start:end] += sound[:end - start]


def reverb(x, seconds=1.8, tone=3500):
    """Convolution with a decaying, darkened noise tail."""
    n = int(seconds * SR)
    ir = RNG.standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / seconds)
    ir = lowpass(ir, tone)
    ir[:int(0.012 * SR)] = 0                      # a short pre-delay
    ir /= np.sqrt(np.sum(ir ** 2))
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)
    return y[:len(x)]


def echo(x, delay, feedback=0.38, taps=5):
    d = int(delay * SR)
    y = x.copy()
    for k in range(1, taps + 1):
        y[k * d:] += x[:-k * d] * feedback ** k
    return y


# ---------- parts ----------
def pad_part(n):
    out = np.zeros(n)
    for bar, (_, notes, _) in enumerate(CHORDS):
        length = int(BAR * SR) + int(0.9 * SR)
        gate = int(BAR * SR) - int(0.05 * SR)
        voice = sum(saw(hz(m), length, d) for m in notes for d in (-9, 0, 8)) / (3 * len(notes))
        add(out, at(bar), voice * adsr(length, 0.35, 1.2, 0.8, 0.45, gate))
    return lowpass(out, 1400)


def bass_part(n):
    out = np.zeros(n)
    for bar, (root, _, _) in enumerate(CHORDS):
        for step in range(8):                     # rolling octave eighths
            note = root + (12 if step % 2 else 0)
            length = int(BEAT / 2 * SR)
            raw = 0.6 * saw(hz(note), length) + 0.4 * pulse(hz(note), length, 0.5)
            e = np.exp(-np.arange(length) / SR / 0.06)
            tone = lowpass(raw, 260) * (1 - e) + lowpass(raw, 1800) * e     # plucky filter sweep
            add(out, at(bar, step / 2), tone * adsr(length, 0.004, 0.18, 0.55, 0.03, length - int(0.02 * SR)))
    return out


def arp_part(n):
    out = np.zeros(n)
    order = (0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 3, 2, 1, 2)
    for bar, (_, _, notes) in enumerate(CHORDS):
        for step in range(16):
            length = int(0.2 * SR)
            note = notes[order[step]]
            tone = pulse(hz(note), length, 0.25) * np.exp(-np.arange(length) / SR / 0.07)
            add(out, at(bar, step / 4), tone * (1.0 if step % 4 == 0 else 0.7))
    return echo(lowpass(out, 3200), 0.75 * BEAT, 0.35, 4)


def lead_part(n):
    out = np.zeros(n)
    for bar, beat, beats, note in LEAD:
        gate = int(beats * BEAT * SR)
        length = gate + int(0.25 * SR)
        t = np.arange(length) / SR
        vib = 1 + 0.008 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.18) / 0.25, 0, 1)
        f = hz(note) * vib
        raw = 0.45 * saw(f, length, -6) + 0.45 * saw(f, length, 6) + 0.25 * pulse(f, length, 0.5)
        add(out, at(bar, beat), lowpass(raw, 2600) * adsr(length, 0.012, 0.4, 0.75, 0.12, gate))
    return echo(out, 0.75 * BEAT, 0.3, 3)


def drum_parts(n):
    kick, snare, hats, toms = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    kn = int(0.4 * SR)
    t = np.arange(kn) / SR
    freq = 46 + 110 * np.exp(-t / 0.045)
    k = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.16)
    k[:int(0.003 * SR)] += RNG.standard_normal(int(0.003 * SR)) * 0.3
    sn = int(0.3 * SR)
    t = np.arange(sn) / SR
    s = (highpass(RNG.standard_normal(sn), 900) * 0.7 * np.exp(-t / 0.09)
         + np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.05))
    hn = int(0.06 * SR)
    h = highpass(RNG.standard_normal(hn), 7000) * np.exp(-np.arange(hn) / SR / 0.018)
    tn = int(0.35 * SR)
    t = np.arange(tn) / SR
    for bar in range(BARS):
        for beat in (0, 2):
            add(kick, at(bar, beat), k, False)
        if bar % 4 == 3:
            add(kick, at(bar, 1.5), k * 0.8, False)
        for beat in (1, 3):
            add(snare, at(bar, beat), s, False)
        for step in range(8):
            add(hats, at(bar, step / 2), h * (1.0 if step % 2 else 0.55), False)
    for i, f0 in enumerate((210, 170, 135, 105)):  # tom fill into the loop's start
        tom = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.4 * np.exp(-t / 0.03))) / SR) * np.exp(-t / 0.12)
        add(toms, at(BARS - 1, 3 + i / 4), tom)
    # 80s gated reverb on the snare: a big room cut short
    room = reverb(snare, 1.2, 5000)
    gate = np.zeros(n)
    for bar in range(BARS):
        for beat in (1, 3):
            a = at(bar, beat)
            gate[a:a + int(0.24 * SR)] = 1
    gate = lowpass(gate, 60, 1)
    return kick, snare + 0.9 * room * gate, hats, toms


def main():
    n = LENGTH + TAIL
    pad, bass, arp, lead = pad_part(n), bass_part(n), arp_part(n), lead_part(n)
    kick, snare, hats, toms = drum_parts(n)
    # sidechain: pad and bass duck under every kick
    duck = np.ones(n)
    env = 1 - 0.55 * np.exp(-np.arange(int(0.45 * SR)) / SR / 0.11)
    for bar in range(BARS):
        for beat in (0, 2):
            a = at(bar, beat)
            duck[a:a + len(env)] = np.minimum(duck[a:a + len(env)], env[:len(duck) - a])
    mix = (0.40 * pad * duck + 0.16 * bass * duck + 0.15 * arp + 0.22 * lead
           + 0.55 * kick + 0.30 * snare + 0.18 * hats + 0.28 * toms)
    mix += reverb(0.20 * pad + 0.14 * arp + 0.15 * lead, 2.2, 3200) * 0.9
    mix = highpass(lowpass(mix, 9000, 1), 28)
    out = mix[:LENGTH].copy()
    out[:TAIL] += mix[LENGTH:]                     # fold the tails onto the start: a seamless loop
    out = np.tanh(1.3 * out / np.max(np.abs(out))) / np.tanh(1.3)
    out *= 0.89 / np.max(np.abs(out))              # peak at -1 dB
    pcm = (out * 32767).astype("<i2")
    data = pcmz(pcm)
    with open(os.path.join(HERE, "music.pcmz"), "wb") as f:
        f.write(data)
    print("music.pcmz: %d samples, %d bytes (a WAV: %d)" % (len(pcm), len(data), 44 + 2 * len(pcm)))
    if len(sys.argv) > 1:
        with wave.open(sys.argv[1], "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())


def pcmz(pcm):
    """The music file for int16 samples `pcm` (format in the module docstring); checks that
    decoding it gives `pcm` back."""
    d2 = np.diff(pcm.astype(np.int64), n=2, prepend=[0, 0])
    planes = (d2 & 0xFFFF).astype("<u2").tobytes()
    z = zlib.compressobj(9, zlib.DEFLATED, 15, 9, zlib.Z_FILTERED)
    body = z.compress(planes[0::2] + planes[1::2]) + z.flush()
    back = np.cumsum(np.cumsum(d2 & 0xFFFF)) & 0xFFFF
    assert np.array_equal(back.astype("<u2").view("<i2"), pcm), "pcmz does not decode back"
    return b"PCMZ" + SR.to_bytes(2, "little") + len(pcm).to_bytes(4, "little") + body


if __name__ == "__main__":
    main()
