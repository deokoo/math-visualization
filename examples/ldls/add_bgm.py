# -*- coding: utf-8 -*-
"""
LDLS 激光驱动光源 配乐 ——「XELINES-EbPhrygianGlassHarmonica」

三要素与库内旧片均不同：
  - 调性：E♭ 弗里几亚（E♭ F G♭ A♭ B♭ C♭ D♭，特征小二度 F）/ 主旋律 E♭4=311.13
          库内 E♭ 此前仅混合利底亚、多利亚、大调布鲁斯、利底亚、自然大调，首次用弗里几亚。
  - 音色：玻璃口琴歌唱连奏（正弦主音 + 柔和 1..4 次谐波 + 4.2Hz 相位积分颤音 + 乐句首滑音）
          + 连续演进「光谱光晕」噪声带通垫（短时 FFT 高斯谱窗，三条不可公度慢漂移共振带，
          无触发点，呼应 LDLS 宽谱连续辐射，全新范式）
          + 极轻 E♭2 持续低音与稀疏拨奏五度。
  - 结构：氙原子谱线间隔序列（Xe emission line spacing 近似）驱动音符时值与乐句加花，
          589/8 分组重音；全程不循环、持续演进。
用法：python add_bgm.py [silent.mp4] [final.mp4]
"""
import hashlib
import math
import os
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BGM = HERE / "ldls_bgm.wav"
FFMPEG = os.environ.get("FFMPEG", "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")
_ROOT = Path("C:/Users/admin/WorkBuddy")
_OLD = Path("C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/github_publish")
SR = 44100
SEED = 58907

ROOT = 311.13                          # E♭4
SCALE = [0, 1, 3, 5, 7, 8, 10]         # E♭ Phrygian
XE_LINES = [0.6, 1.1, 0.8, 1.5, 0.5, 1.3, 0.9, 1.7, 0.7, 1.2, 0.6, 1.4, 1.0, 0.8]

# 4 手写歌唱性乐句（音阶级数，允许超出一个八度）
PHRASES = [
    [0, 1, 3, 4, 3, 1, 0, -2, 0, 3, 5, 4, 3, 1],
    [3, 4, 5, 7, 5, 4, 3, 1, 3, 4, 3, 1, 0, -2],
    [5, 7, 8, 7, 5, 4, 3, 4, 5, 3, 1, 0, 2, 1],
    [3, 1, 0, -2, 1, 3, 4, 3, 1, 0, -2, 0, 0, 0],
]


def pitch(deg):
    """Semitone index -> Hz in E♭ Phrygian (integer degrees, octave wrap)."""
    octv = math.floor(deg / 7.0)
    st = SCALE[int(deg) % 7]
    return ROOT * (2.0 ** ((st + 12 * octv) / 12.0))


def glass_voice(buf, start, freq, dur, amp, rng, glide=0.0):
    """Singing glass harmonica tone: slow attack, soft harmonic sheen, phase-integrated vibrato."""
    i0 = max(0, int(start * SR))
    i1 = min(len(buf), int((start + dur) * SR))
    n = i1 - i0
    if n <= 8:
        return
    tt = np.arange(n, dtype=np.float64) / SR
    # 4.2Hz vibrato, phase-integrated (30ms delayed onset)
    vib = 0.0032 * np.clip(tt / 0.30, 0, 1) * np.sin(2 * np.pi * 4.2 * tt)
    f0 = freq * (1.0 + vib)
    if glide > 0:
        f0 = f0 * (1.0 - glide * np.exp(-tt / 0.09))
    ph = 2 * np.pi * np.cumsum(f0) / SR
    # gentle attack + long smooth release
    atk = np.clip(tt / 0.085, 0, 1) ** 1.4
    rel = np.clip((dur - tt) / 0.28, 0, 1) ** 1.2
    env = atk * rel * (0.88 + 0.12 * np.exp(-tt / 0.7))
    tone = (np.sin(ph) + 0.20 * np.sin(2 * ph + 0.3)
            + 0.075 * np.sin(3 * ph + 0.8) + 0.025 * np.sin(4 * ph))
    buf[i0:i1] += amp * env * tone


def halo_pad(buf, duration, rng):
    """Noise-excited broadband halo: 3 slowly sweeping Gaussian spectral bands via STFT."""
    n = len(buf)
    hop, win = 8192, 16384
    noise = rng.normal(0, 1, n)
    freqs = np.fft.rfftfreq(win, 1.0 / SR)
    window = np.hanning(win)
    out = np.zeros(n + win, dtype=np.float64)
    wsum = np.zeros(n + win, dtype=np.float64)
    for pos in range(0, n, hop):
        seg = noise[pos:pos + win]
        if len(seg) < win:
            seg = np.pad(seg, (0, win - len(seg)))
        tt = (pos + win * 0.5) / SR / duration
        # three incommensurate slow-sweeping resonance centers
        c1 = 260.0 + 130.0 * math.sin(2 * np.pi * 0.031 * tt + 0.4)
        c2 = 720.0 + 240.0 * math.sin(2 * np.pi * 0.019 * tt + 1.7)
        c3 = 1580.0 + 360.0 * math.sin(2 * np.pi * 0.011 * tt + 2.9)
        spec = np.fft.rfft(seg * window)
        gain = (0.55 * np.exp(-0.5 * ((freqs - c1) / 95.0) ** 2)
                + 0.34 * np.exp(-0.5 * ((freqs - c2) / 210.0) ** 2)
                + 0.20 * np.exp(-0.5 * ((freqs - c3) / 380.0) ** 2))
        shaped = np.fft.irfft(spec * gain, n=win) * window
        out[pos:pos + win] += shaped
        wsum[pos:pos + win] += window * window
    wsum = np.maximum(wsum, 1e-6)
    pad = out[:n] / wsum[:n]
    # normalize to stable RMS, slow global swell (no repeating cycle)
    pad *= 0.055 / (np.std(pad) + 1e-9)
    rise = np.clip(np.arange(n) / (SR * 2.5), 0, 1)
    swell = 0.78 + 0.22 * np.sin(2 * np.pi * 0.014 * np.arange(n) / SR + 0.5)
    buf[:] += pad * rise * swell


def make_bgm(duration, out_path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    t = np.arange(n, dtype=np.float64) / SR

    halo_pad_full = np.zeros(n)
    halo_pad(halo_pad_full, duration, rng)

    # continuous soft sub-bass drone E♭2 with slow breathing
    f_sub = ROOT / 4.0
    drone = (0.045 * np.sin(2 * np.pi * f_sub * t)
             + 0.014 * np.sin(2 * np.pi * 2 * f_sub * t + 0.4))
    drone *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.017 * t + 1.1)

    mel = np.zeros(n)
    flat = [d for ph in PHRASES for d in ph]
    raw = [XE_LINES[(i + (i // 8) * 3) % len(XE_LINES)] for i in range(len(flat))]
    scale = (duration - 1.2) / sum(raw)
    durs = [r * scale for r in raw]
    t0 = 0.5
    k = 0
    for pi, ph in enumerate(PHRASES):
        for j, deg in enumerate(ph):
            # subtle micro-variation from Xe line index (never int shift of scale pitch)
            micro = 0.0 if XE_LINES[(k + pi * 2) % len(XE_LINES)] < 1.0 else 0.003
            f = pitch(max(-4, min(9, deg))) * (1.0 + micro)
            accent = 1.0 + (0.14 if (k % 13 == 0) else 0.0)   # 589/8 accent
            amp = (0.135 + 0.012 * (pi % 2)) * accent
            glide = 0.018 if j == 0 and pi > 0 else 0.0
            glass_voice(mel, t0, f, durs[k] * 1.22, amp, rng, glide)
            t0 += durs[k]
            k += 1

    # sparse soft low fifth plucks (one per phrase, not a pulse train)
    bass = np.zeros(n)
    for pi in range(len(PHRASES)):
        bs = 3.0 + pi * (duration - 5.0) / len(PHRASES)
        glass_voice(bass, bs, ROOT / 2.0 * 1.5, 2.8, 0.032, rng, 0.0)

    mix = mel + halo_pad_full + drone + bass
    # gentle fade in/out
    fade = np.clip(t / 0.8, 0, 1) * np.clip((duration - t) / 1.4, 0, 1)
    mix *= fade
    peak = np.max(np.abs(mix)) + 1e-9
    mix = 0.86 * mix / peak
    pcm = np.clip(mix * 32767, -32768, 32767).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐已生成: {out_path} ({duration:.1f}s, E♭ 弗里几亚 / 玻璃口琴 + 光谱光晕垫)")
    return out_path


def discover_old_bgms():
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    kept = set()
    for p in found:
        if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() != self_sha:
            kept.add(p)
    return sorted(kept)


def _load_mono(path, seconds=56.0):
    with wave.open(str(path), "rb") as wf:
        nf = min(wf.getnframes(), int(SR * seconds))
        raw = wf.readframes(nf)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def verify(path):
    step = 8
    x = _load_mono(path)[::step]
    print("\n[配乐差异检验]")
    worst, worst_name = 0.0, ""
    old = discover_old_bgms()
    for p in old:
        y = _load_mono(p)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), "%s/%s" % (p.parent.name, p.stem)
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    xx = _load_mono(path, seconds=22)
    a = 1 - np.exp(-2 * np.pi * 4000 / SR)
    lp = np.zeros(len(xx)); acc = 0.0
    for i in range(len(xx)):
        acc += a * (float(xx[i]) - acc); lp[i] = acc
    z = lp[::8] - lp[::8].mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / 8), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（低通4k+step8，跳过 <0.4s）: {peak:.3f} "
          f"→ {'无循环' if peak < 0.8 else '需检查'}")
    return worst, peak


def get_duration(video):
    out = subprocess.run([FFMPEG, "-i", str(video)], stderr=subprocess.STDOUT,
                         stdout=subprocess.PIPE, text=True).stdout
    import re
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 56.0


def main():
    silent = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "ldls_silent.mp4"
    final = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "ldls_final.mp4"
    dur = get_duration(silent) if silent.exists() else 56.0
    make_bgm(dur, BGM)
    verify(BGM)
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", str(silent), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
           "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final)]
    subprocess.run(cmd, check=True)
    print("成片:", final)


if __name__ == "__main__":
    main()
