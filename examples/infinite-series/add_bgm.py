#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""无穷级数收敛性图鉴 配乐 ——「SERIES-PreparedPiano-Gm」

三要素与库内旧片均不同：
  - 调性：G 自然小调（G A B C D E F，无 ♯4 / 无 Hijaz 增二度）/ G3=196.00
  - 音色：预置钢琴（螺丝/橡皮改音：非谐波泛音 + 短促木质敲击 + 失谐双弦拍频）
          + 弦乐 tremolo（时变截止频率一阶低通 + 5.7Hz 颤音）+ 低音鼓（下滑正弦 + 低通噪声）
  - 结构：欧拉函数 φ(n) 序列生成事件间隔与音级，89/8 分组重音，全程演进不循环

用法：python add_bgm.py [silent.mp4] [final.mp4]
"""
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_ROOT = Path("C:/Users/admin/WorkBuddy")
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe"]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 196.00                            # G3
SCALE = [0, 2, 3, 5, 7, 8, 10]           # G natural minor
SEED = 1205
BEAT = 0.26
GROUP = 89.0 / 8.0 * BEAT                # 89/8 分组重音


def totient(n):
    """Euler phi(n): count of integers <= n coprime to n."""
    res = n
    p = 2
    while p * p <= n:
        if n % p == 0:
            while n % p == 0:
                n //= p
            res -= res // p
        p += 1
    if n > 1:
        res -= res // n
    return res


PHI = np.array([totient(i) for i in range(1, 513)], dtype=float)


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


def events_of(duration):
    """φ(n) 非周期事件流；返回 (pos, deg, accent, phi)。"""
    pos, idx, out = 0.14, 0, []
    while pos < duration - 0.8:
        ph = PHI[idx % len(PHI)]
        gap = 0.105 + 0.030 * (ph % 9) + 0.012 * ((idx * 5) % 7)
        deg = (int(PHI[(idx * 7 + 3) % len(PHI)]) + idx) % 7
        accent = abs(pos / GROUP - round(pos / GROUP)) < 0.055
        out.append((pos, deg, accent, ph))
        pos += gap
        idx += 1
    return out


def one_pole_lp(x, cutoff, dt=1.0 / SR):
    """一阶低通；cutoff 可为标量或逐样本数组（数组时循环内 float(a[i])）。"""
    a = 1.0 - np.exp(-2.0 * np.pi * np.asarray(cutoff, dtype=float) * dt)
    y = np.zeros_like(x)
    acc = 0.0
    if a.ndim == 0:
        av = float(a)
        for i in range(len(x)):
            acc += av * (x[i] - acc)
            y[i] = acc
    else:
        for i in range(len(x)):
            acc += float(a[i]) * (x[i] - acc)
            y[i] = acc
    return y


def prep_piano_note(audio, start, f0, dur, amp, rng):
    """预置钢琴：非谐波泛音 [1,2.07,3.21,4.63,6.14] + 木质瞬态 + 失谐双弦。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.004)) * np.exp(-2.3 * u)
    tone = np.zeros_like(loc)
    for ratio, a, dk in ((1.0, 1.0, 1.0), (2.07, 0.42, 1.5), (3.21, 0.28, 2.1),
                         (4.63, 0.17, 2.8), (6.14, 0.09, 3.4)):
        tone += a * np.sin(2 * np.pi * f0 * ratio * loc + 0.3 * ratio) * np.exp(-dk * loc)
    tone += 0.45 * np.sin(2 * np.pi * f0 * 1.003 * loc + 0.2) * np.exp(-1.9 * loc)
    knock = one_pole_lp(rng.normal(size=len(loc)), 2400.0) * np.exp(-loc * 55.0)
    audio[s0:s1] += amp * env * (0.7 * tone + 0.12 * knock) / 1.7


def tremolo_string(audio, start, f0, dur, amp, rng):
    """弦乐 tremolo：谐波弦体 + 时变低通 cutoff 数组 + 5.7Hz 振幅颤音。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.35)) * np.exp(-0.55 * u)
    phase = 2 * np.pi * f0 * loc
    raw = np.zeros_like(loc)
    for k in range(1, 8):
        raw += np.sin(k * phase + 0.17 * k) / (k ** 1.05)
    cut = 700.0 + 900.0 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.21 * loc + u * 1.3))
    body = one_pole_lp(raw, cut)            # cutoff 为数组 -> 走 float(a[i]) 分支
    trem = 0.72 + 0.28 * np.sin(2 * np.pi * 5.7 * loc + 0.4)
    audio[s0:s1] += amp * env * (0.5 * raw + 0.9 * body) * trem / 2.0


def low_drum(audio, start, amp, rng):
    """低音鼓：下滑正弦皮膜 + 低通噪声击打。"""
    dur = 0.46
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    f = 92.0 * np.exp(-loc * 9.0) + 48.0
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-loc * 6.0)
    noise = one_pole_lp(rng.normal(size=len(loc)), 320.0) * np.exp(-loc * 18.0)
    audio[s0:s1] += amp * (0.8 * body + 0.25 * noise)


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)

    # 极缓慢演进的低频底床：无理数比例漂移，无和弦表、不循环
    t = np.arange(n) / SR
    audio += 0.0065 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.023 * t + 0.5) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * t)
    audio += 0.0032 * np.sin(2 * np.pi * ROOT * 1.41421356
                             * (1 + 0.0008 * np.sin(2 * np.pi * 0.019 * t)) * t)

    # 弦乐 tremolo：每个 89/8 分组起点一记长音，音级随 φ 漂移
    t_pos = 0.18
    k = 0
    while t_pos < duration - 2.6:
        deg = int(PHI[(k * 11 + 5) % len(PHI)]) % 7
        tremolo_string(audio, t_pos, pitch(deg) / 2.0,
                       2.6 + 0.6 * (PHI[(k * 3) % len(PHI)] % 4), 0.072, rng)
        t_pos += GROUP * (1.0 + 0.28 * (PHI[(k * 5 + 1) % len(PHI)] % 5))
        k += 1

    # 预置钢琴：每个 φ 事件一音，分组处加重音并移调
    for i, (pos, deg, accent, ph) in enumerate(ev):
        shift = int(PHI[(i * 5 + 2) % len(PHI)]) % 7
        f0 = pitch(deg + shift) * (2.0 if i % 11 == 0 else 1.0)
        prep_piano_note(audio, pos, f0,
                        0.9 + 0.35 * (int(ph) % 5),
                        0.105 if accent else 0.072, rng)

    # 低音鼓：89/8 分组重音 + 稀疏 φ  subdivision
    t_pos = 0.0
    j = 0
    while t_pos < duration - 0.6:
        low_drum(audio, t_pos + 0.01, 0.16 if j % 2 == 0 else 0.12, rng)
        t_pos += GROUP
        j += 1
    for i, (pos, deg, accent, ph) in enumerate(ev):
        if int(ph) % 7 == 0:
            low_drum(audio, pos + 0.02, 0.075, rng)

    # 收尾与软限幅
    fade = np.ones(n)
    fi, fo = int(0.5 * SR), int(1.2 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.45 * audio * fade) / 1.45
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐生成: {path}  ({duration:.2f}s, Euler-phi, G natural minor)")
    print(f"  φ(1..16) = {[int(v) for v in PHI[:16]]}")


def discover_old_bgms():
    """覆盖 bgm.wav / pde_bgm / plasma_bgm / chaos_bgm / bgm_monkey_saddle 等命名。"""
    found = set()
    for pat in ("*/bgm*.wav", "*/*/bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    found.discard(BGM)
    return sorted(found)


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
    old = discover_old_bgms()
    for p in old:
        y = _load_mono(p)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        worst = max(worst, abs(cos))
        print(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（跳过 <0.4s）: {peak:.3f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "infinite_series_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "infinite_series_final.mp4"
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
    print(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
