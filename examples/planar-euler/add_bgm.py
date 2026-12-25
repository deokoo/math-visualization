#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""平面图与欧拉公式 配乐 ——「PLATONIC-BbNatMinorCello」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：B♭ 自然小调（B♭ C D♭ E♭ F G♭ A♭，特征降六级 G♭、降七级 A♭）
          / 主旋律 B♭3=233.08；库内 B♭ 只有大调、多利亚、吕底亚、和声小调（含 A 自然），首次自然小调。
  - 音色：大提琴连奏（带限谐波 1..10 + 琴体共振峰 220/450/1200Hz + 弓压慢起音
          + 5.1Hz 相位积分揉弦 + 乐句首 portamento，手写 4 乐句歌唱性旋律）
          + 连续演进合唱「啊」元音暖垫（F1/F2/F3=730/1090/2440Hz 共振峰加权，三声部不可公度慢漂移、无触发点）
          + 极轻拨弦低音（每乐句一次，非脉冲列车）
  - 结构：柏拉图立体面数序列 (4,6,8,12,20) 映射音符时值、331/8 分组重音；全程不循环。
用法：python add_bgm.py [silent.mp4] [final.mp4]
"""
import hashlib
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_ROOT = Path("C:/Users/admin/WorkBuddy")
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe",
               Path("C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 233.08                       # B♭3
SCALE = [0, 2, 3, 5, 7, 8, 10]      # B♭ 自然小调
SEED = 33101
BEAT = 0.25
GROUP = 331.0 / 8.0 * BEAT

PLATONIC_FACES = [4, 6, 8, 12, 20]  # 四面体/立方体/八面体/十二面体/二十面体的面数
DUR_MAP = {4: 0.34, 6: 0.42, 8: 0.50, 12: 0.62, 20: 0.76}

PHRASES = [
    [0, 2, 3, 4, 5, 4, 2, 0],
    [2, 3, 4, 3, 2, 1, 0, 2],
    [4, 5, 6, 5, 7, 6, 5, 4],
    [5, 4, 3, 2, 4, 2, 1, 0],
]
PAD_ROOTS = [116.54, 174.61, 155.56]  # B♭2 / F3 / E♭3
BASS_ROOTS = [116.54, 92.50, 155.56, 116.54]  # B♭2 / G♭2 / E♭3 / B♭2


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.3
    e[-r:] = np.linspace(1, 0, r) ** 1.2
    return e


def cello(audio, start, freq, dur, amp, rng, slide_from=None):
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    f = np.full(n, float(freq))
    if slide_from:
        f = slide_from + (freq - slide_from) * np.exp(-t / 0.065)
    vib = 1.0 + 0.0042 * np.sin(2 * np.pi * 5.1 * t) * np.minimum(1.0, t / 0.42)
    phase = 2 * np.pi * np.cumsum(f * vib) / SR
    phase2 = 2 * np.pi * np.cumsum(f * 1.0031 * vib) / SR  # 双弦微失谐（5.36 音分）
    sig = np.zeros(n)
    for k in range(1, 11):
        sig += (1.0 / k ** 1.15) * np.sin(k * phase + 0.11 * k)
        sig += 0.62 * (1.0 / k ** 1.55) * np.sin(k * phase2 + 0.23 * k)
    # 琴体共振峰频域加权（220 / 450 / 1200Hz）
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    body = (1.0 + 0.85 * np.exp(-((freqs - 220) / 110) ** 2)
            + 0.55 * np.exp(-((freqs - 450) / 180) ** 2)
            + 0.35 * np.exp(-((freqs - 1200) / 400) ** 2))
    sig = np.fft.irfft(spec * body, n=n)
    sig /= np.max(np.abs(sig)) + 1e-9
    # 柔和弓擦气声
    bow = rng.normal(0, 1, n)
    bow = np.convolve(bow, np.ones(24) / 24, mode="same")
    sig += 0.016 * bow
    env = _env(n, 0.095, 0.16)
    audio[i0:i0 + n] += amp * env * sig


def vowel_pad(audio, duration):
    """连续演进的合唱「啊」元音暖垫：无触发点、三声部不可公度慢漂移。"""
    n = len(audio)
    t = np.arange(n) / SR
    rates = [0.037, 0.053, 0.071]
    amps = [0.052, 0.040, 0.030]
    for voice, (base, rate, amp) in enumerate(zip(PAD_ROOTS, rates, amps)):
        f = base * (1.0 + 0.0022 * np.sin(2 * np.pi * rate * t + voice * 1.7))
        phase = 2 * np.pi * np.cumsum(f) / SR
        # 非正弦 tanh 调制器 + 不可公度比 2.399（脱离纯正弦谐波垫族）
        mod = 0.72 * np.tanh(1.8 * np.sin(2.399 * phase + voice * 1.3))
        sig = np.sin(phase + mod)
        # 「啊」元音共振峰区域的非整数谐波染色（F1/F2/F3 近似）
        sig += 0.26 * np.sin(3.07 * phase + 0.4 * voice)
        sig += 0.14 * np.sin(4.63 * phase + 0.9 * voice)
        sig += 0.07 * np.sin(9.71 * phase + 1.5 * voice)
        sig = np.tanh(1.25 * sig)
        sig /= np.max(np.abs(sig)) + 1e-9
        # 全曲缓慢呼吸，无重复触发
        breath = 0.72 + 0.28 * np.sin(2 * np.pi * (0.041 + 0.013 * voice) * t + voice)
        audio[:] += amp * 0.78 * breath * sig


def pluck_bass(audio, start, freq, amp, rng):
    i0 = int(start * SR)
    n = min(int(1.15 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    # 三角波近似 + 轻二/三次谐波
    sig = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))
    sig += 0.18 * np.sin(4 * np.pi * freq * t + 0.4)
    env = np.exp(-t / 0.42) * np.minimum(1.0, t / 0.012)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    vowel_pad(audio, duration)

    flat = [d for ph in PHRASES for d in ph]
    idx_faces = [PLATONIC_FACES[(i + (i // 8)) % len(PLATONIC_FACES)] for i in range(len(flat))]
    raw = [DUR_MAP[f] for f in idx_faces]
    scale_t = (duration - 0.7) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.35
    k = 0
    for pi, ph in enumerate(PHRASES):
        pluck_bass(audio, t, BASS_ROOTS[pi], 0.085, rng)
        prev_f = None
        for j, deg in enumerate(ph):
            f = pitch(deg, octave=0 if deg < 5 else 0)
            dur = durs[k]
            accent = 1.0 + (0.10 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.16 + 0.018 * (pi % 2)) * accent
            slide = prev_f if j == 0 else None
            cello(audio, t, f, dur * 1.12, amp, rng, slide_from=slide)
            prev_f = f
            t += dur
            k += 1
        t += 0.20  # 乐句呼吸

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80
    audio = np.tanh(audio * 1.02) * 0.92
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐已生成: {path} ({duration:.1f}s, B♭ 自然小调, 大提琴抒情版)")
    print(f"  音符数 {k}，乐句数 {len(PHRASES)}")


def discover_old_bgms():
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    kept = set()
    for p in found:
        if not p.exists():
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() == self_sha:
            continue
        kept.add(p)
    return sorted(kept)


def _load_mono(path, seconds=8):
    with wave.open(str(path), "rb") as wf:
        nf = min(wf.getnframes(), int(SR * seconds))
        raw = wf.readframes(nf)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def verify(path):
    step = 8
    x = _load_mono(path)[::step]
    print("\n[配乐差异检验]")
    worst = 0.0
    worst_name = ""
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
    z = lp[::8]
    z = z - z.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / 8), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（低通4k+step8，跳过 <0.4s）: {peak:.3f} "
          f"→ {'无循环' if peak < 0.8 else '需检查'}")
    return worst, peak


def get_duration(video):
    out = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(video)],
                         capture_output=True, text=True, errors="ignore")
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out.stderr)
    if not m:
        raise RuntimeError("无法读取视频时长")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "pl_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "planar_euler_final.mp4"
    if not src.exists():
        raise SystemExit(f"找不到输入视频: {src}")
    dur = get_duration(src)
    print(f"视频时长: {dur:.2f}s")
    make_bgm(dur, BGM)
    worst, peak = verify(BGM)
    assert worst < 0.1 and peak < 0.8, "配乐差异或无循环检验未通过"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error",
           "-i", str(src), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    print(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
