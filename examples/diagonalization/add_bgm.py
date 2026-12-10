#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对角化 配乐 ——「LYRA-FPentaBallad」（抒情旋律版，替换初版 MOSER-BDorianPulsar）

初版问题：窄占空比脉冲列车 + 非整数搬移啁啾铃 + 每 0.1~0.2s 一个事件，
听感像电报机/激光枪，没有旋律线。本版改为旋律驱动的慢板小品：

三要素与库内旧片均不同：
  - 调性：F 大调五声（F G A C D，无半音摩擦）/ F3=174.61
          （旧片 F 调只有八声音阶、对称增音阶、弗里几亚；五声音阶此前只用过三个小调五声）
  - 音色：软锤钢琴（四分音加法合成 + 锤击瞬态）+ 连续弦乐垫（三声部不可公度滑移，
          六次谐波带限，无触发点）+ 持续低音提琴 drone（连续频率漂移）
  - 结构：手写 4 个 8 拍乐句（A/B/C/D）经 6 段变奏（再现 / 低音回应 / 加花 /
          逆行慢速 / 尾声），rubato 呼吸由两个不可公度低频叠加，全程不循环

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
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 174.61                 # F3
PENTA = [0, 2, 4, 7, 9]       # F G A C D
SEED = 6817

# 4 个 8 拍乐句：(音阶度数, 拍数)
PH_A = [(0, 1), (2, 1), (3, 2), (4, 1), (3, 1), (2, 2)]
PH_B = [(1, 1), (2, 1), (3, 1), (4, 1), (3, 2), (2, 2)]
PH_C = [(5, 1), (6, 1), (5, 2), (4, 1), (3, 1), (2, 2)]
PH_D = [(3, 1), (4, 1), (5, 1), (4, 1), (3, 2), (2, 2)]


def pitch(deg):
    """音阶度数（标量或数组、可浮点、可跨八度）→ 频率。"""
    d = np.asarray(deg, dtype=float)
    k = np.floor(d).astype(int)
    scale = np.asarray(PENTA, dtype=float)
    semi = scale[k % len(PENTA)] + 12 * (k // len(PENTA))
    nxt = scale[(k + 1) % len(PENTA)] + 12 * ((k + 1) // len(PENTA))
    semi = semi + (d - np.floor(d)) * (nxt - semi)
    out = ROOT * 2 ** (semi / 12.0)
    return float(out) if np.ndim(deg) == 0 else out


def rubato(t):
    """两个不可公度低频叠加的呼吸起伏，避免周期感。"""
    return 1.0 + 0.085 * np.sin(2 * np.pi * 0.037 * t + 0.4) \
               + 0.055 * np.sin(2 * np.pi * 0.061 * t + 1.9)


def build_events(duration):
    """6 段变奏 → 绝对时间上的音符事件。"""
    seq = []
    # (乐句, 基音区, 是否加花, 速度系数)
    plan = [
        (PH_A, 5, False, 1.00), (PH_B, 5, False, 1.00),
        (PH_C, 0, False, 1.00), (PH_D, 5, False, 1.00),
        (PH_A, 5, True, 1.00), (PH_B, 5, True, 1.00),
        (PH_B, 5, False, 1.22), (PH_A, 5, False, 1.22),
        (PH_C, 0, True, 1.00), (PH_D, 5, True, 1.00),
        (list(reversed(PH_A)), 5, False, 1.00),
    ]
    total_beats = 0.0
    for phrase, base, orn, sp in plan:
        total_beats += sum(b for _, b in phrase) * sp
    beat = (duration - 6.5) / total_beats

    pos, ev = 1.4, []
    for si, (phrase, base, orn, sp) in enumerate(plan):
        for deg, beats in phrase:
            dt = beats * beat * sp * rubato(pos)
            ev.append((pos, pitch(deg + base), dt, si))
            pos += dt
            if orn and beats >= 2:
                # 长音中间插一个经过音，时值短而轻
                dt2 = 0.45 * beat
                ev.append((pos, pitch(deg + base + 1), dt2, si))
                pos += dt2
        pos += 0.35 * beat * rubato(pos)   # 乐句间呼吸

    # 尾声：四个长音渐弱收束
    tail = [(5, 1.35), (3, 1.35), (1, 1.35), (0, 1.8)]
    for deg, beats in tail:
        dt = beats * beat * 1.15
        if pos + dt > duration - 0.6:
            break
        ev.append((pos, pitch(deg), dt, 99))
        pos += dt
    return [(p, f, d, s) for p, f, d, s in ev if p + d < duration - 0.2]


def _flatten(plan):
    for phrase, *_ in plan:
        for note in phrase:
            yield note


def piano_note(audio, start, f0, dur, amp, is_tail=False):
    """软锤钢琴：四分音自然衰减 + 极轻锤击瞬态。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    attack = 1.0 - np.exp(-loc / 0.009)
    tone = np.zeros_like(loc)
    for ratio, a, decay in ((1.0, 1.00, 2.0), (2.0, 0.26, 3.3),
                            (3.0, 0.10, 5.1), (4.0, 0.04, 7.4)):
        tone += a * np.sin(2 * np.pi * f0 * ratio * loc + 0.17 * ratio) \
            * np.exp(-decay * loc / dur)
    hammer = 0.035 * np.exp(-loc * 90.0) * np.sin(2 * np.pi * f0 * 6.1 * loc)
    audio[s0:s1] += amp * attack * (tone + hammer)


def string_pad(audio, duration):
    """连续弦乐垫：三声部不可公度滑移，六次谐波带限，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    voices = [
        (0.0, -6.0, 0.031, 0.2, 0.30),
        (2.0, 5.0, 0.023, 1.7, 0.22),
        (4.0, 10.0, 0.017, 3.1, 0.18),
    ]
    for deg0, detune, rate, phase, amp in voices:
        deg = deg0 + 0.85 * np.sin(2 * np.pi * rate * t + phase)
        f = pitch(deg) * 2 ** (detune / 1200.0)
        ph = 2 * np.pi * np.cumsum(f) / SR
        body = np.zeros_like(t)
        for h in range(1, 7):
            body += (1.0 / h**1.25) * np.sin(h * ph)
        # 低通随 slow envelope 缓慢开合，整体呼吸
        cutoff = 620.0 + 260.0 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.013 * t + phase))
        filt = np.zeros_like(body)
        acc = 0.0
        for i in range(n):
            a = 1.0 - np.exp(-2 * np.pi * cutoff[i] / SR)
            acc += a * (body[i] - acc)
            filt[i] = acc
        swell = (0.55 + 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.019 * t + phase)))
        audio += amp * 0.12 * swell * filt


def bass_drone(audio, duration):
    """低音提琴持续音：连续频率漂移 + 三次泛音，无重复触发。"""
    n, t = len(audio), np.arange(len(audio)) / SR
    f = ROOT / 2 * (1.0 + 0.0016 * np.sin(2 * np.pi * 0.011 * t + 0.8)
                    + 0.0009 * np.sin(2 * np.pi * 0.017 * t + 2.3))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.09 * np.sin(3 * ph)
    swell = 0.6 + 0.4 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.009 * t + 1.1))
    audio += 0.045 * swell * tone


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    bass_drone(audio, duration)
    string_pad(audio, duration)

    ev = build_events(duration)
    for pos, f0, dur, si in ev:
        amp = 0.155 if si != 99 else 0.115
        if si in (3, 9):
            amp *= 1.10
        piano_note(audio, pos, f0, dur, amp, si == 99)

    # 极轻气声层，避免纯合成器的干涩
    rng = np.random.default_rng(SEED)
    air = one_pole_lp(rng.normal(size=n), 1400.0)
    t = np.arange(n) / SR
    audio += 0.0022 * air * (0.5 + 0.5 * np.sin(2 * np.pi * 0.008 * t + 0.3))

    fade = np.ones(n)
    fi, fo = int(0.8 * SR), int(2.0 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.20 * audio * fade) / 1.20
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())
    print(f"配乐生成: {path}  ({duration:.2f}s, F 大调五声, 抒情旋律版)")
    print(f"  音符数 {len(ev)}，首 8 音: "
          f"{[(round(p, 2), round(f, 1)) for p, f, _, _ in ev[:8]]}")


def one_pole_lp(x, cutoff, dt=1.0 / SR):
    a = 1.0 - np.exp(-2.0 * np.pi * cutoff * dt)
    y = np.zeros_like(x)
    acc = 0.0
    av = float(a)
    for i in range(len(x)):
        acc += av * (x[i] - acc)
        y[i] = acc
    return y


def discover_old_bgms():
    """覆盖 bgm*.wav / pde_bgm / plasma_bgm / chaos_bgm；按内容 SHA256 排除自身副本。"""
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*/bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    kept = set()
    for p in found:
        if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() != self_sha:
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
    xl = one_pole_lp(x, 4000.0 / step)
    z = xl[::4] - xl[::4].mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step / 4), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（低通4k+step4，跳过 <0.4s）: {peak:.3f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "diagonalization_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "diagonalization_final.mp4"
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
