#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图着色 配乐 ——「BOWLINE-BLydian」（歌唱性旋律版）

延续用户 2026-12-10 反馈：旋律线必须连贯、有歌唱性，避免短促脉冲列车与
非整数搬移啁啾等实验音色。本片用独奏小提琴式连奏旋律 + 温暖风琴垫 + 拨弦低音。

三要素与库内旧片均不同：
  - 调性：B 利底亚（B C♯ D♯ E♯ F♯ G♯ A♯，含特征 ♯4=E♯）/ B3=246.94
          （旧片 B 调只有洛克里亚 B2、旋律小调 B2；本片首次用 B 利底亚与 B3 基频）
  - 音色：独奏小提琴连奏（带限锯齿 + 琴体 formant 共振 + 连续颤音 + 柔滑起音 +
          乐句间 portamento）+ 温暖风琴垫（奇偶混合谐波 + 三路微失谐 + 慢速开合滤波）
          + 拨弦低音（每乐句一次，非脉冲列车）
  - 结构：Rudin–Shapiro 自相似序列 r(n)=二进制相邻'11'个数 mod 2 生成乐句变奏顺序
          与 rubato 呼吸，全程不循环。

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
ROOT = 246.94                       # B3
LYDIAN = [0, 2, 4, 6, 7, 9, 11]     # B C# D# E# F# G# A#
SEED = 2310

# 4 个 8 拍乐句：(音阶度数, 拍数) —— 明快上行的旋律线，流畅可唱
PH_A = [(2, 1), (4, 1), (5, 2), (6, 1), (5, 1), (4, 2)]
PH_B = [(4, 1), (5, 1), (4, 1), (3, 1), (2, 2), (4, 2)]
PH_C = [(6, 1), (7, 1), (6, 2), (5, 1), (4, 1), (2, 2)]
PH_D = [(3, 1), (2, 1), (1, 1), (0, 2), (2, 1), (0, 2)]


def rudin_shapiro(n):
    """r(n) = 二进制表示中相邻 '11' 出现次数 mod 2。"""
    b = bin(n)[2:]
    return sum(1 for i in range(len(b) - 1) if b[i] == '1' and b[i + 1] == '1') % 2


RS = [rudin_shapiro(n) for n in range(512)]


def pitch(deg):
    """音阶度数（标量或数组、可浮点、可跨八度）→ 频率。"""
    d = np.asarray(deg, dtype=float)
    k = np.floor(d).astype(int)
    scale = np.asarray(LYDIAN, dtype=float)
    semi = scale[k % len(LYDIAN)] + 12 * (k // len(LYDIAN))
    nxt = scale[(k + 1) % len(LYDIAN)] + 12 * ((k + 1) // len(LYDIAN))
    semi = semi + (d - np.floor(d)) * (nxt - semi)
    out = ROOT * 2 ** (semi / 12.0)
    return float(out) if np.ndim(deg) == 0 else out


def rubato(t):
    return 1.0 + 0.075 * np.sin(2 * np.pi * 0.041 * t + 0.7) \
               + 0.048 * np.sin(2 * np.pi * 0.067 * t + 2.1)


def build_events(duration):
    """由 Rudin–Shapiro 序列选乐句变奏 → 绝对时间上的音符事件。"""
    phrases = [PH_A, PH_B, PH_C, PH_D]
    plan = []
    order = [0, 1, 2, 3, 0, 2, 1, 3, 3, 1, 2, 0]   # 12 段，段序由 RS 微调
    for si, base_idx in enumerate(order):
        orn = bool(RS[si])                     # 加花与否由 RS 决定
        sp = 1.0 + 0.16 * (RS[si + 7] - 0.5)   # 速度微变
        plan.append((phrases[base_idx], 0 if si < 2 else 7, orn, sp))
    total_beats = sum(sum(b for _, b in ph) * sp for ph, _, _, sp in plan)
    beat = (duration - 7.0) / total_beats

    pos, ev = 1.6, []
    for si, (phrase, octave, orn, sp) in enumerate(plan):
        for j, (deg, beats) in enumerate(phrase):
            dt = beats * beat * sp * rubato(pos)
            ev.append((pos, pitch(deg + octave), dt, si, j == 0))
            pos += dt
            if orn and beats >= 2:
                dt2 = 0.42 * beat
                ev.append((pos, pitch(deg + octave + 1), dt2, si, False))
                pos += dt2
        pos += 0.38 * beat * rubato(pos)
    # 尾声：渐弱收束到主音
    tail = [(7, 1.2), (5, 1.2), (2, 1.2), (0, 1.6)]
    for deg, beats in tail:
        dt = beats * beat * 1.12
        if pos + dt > duration - 0.7:
            break
        ev.append((pos, pitch(deg), dt, 99, False))
        pos += dt
    return [(p, f, d, s, first) for p, f, d, s, first in ev if p + d < duration - 0.2]


def violin_note(audio, start, f0, dur, amp, first=False):
    """独奏小提琴连奏：带限锯齿 + 琴体 formant + 连续颤音 + 柔起音 + 乐句首 portamento。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    # 连续颤音（相位积分，避免周期跳变）
    vib_hz = 5.3 + 0.4 * np.sin(2 * np.pi * 0.037 * loc + f0)
    vib_depth = 0.0028 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.021 * loc))
    vib = 1.0 + vib_depth * np.sin(2 * np.pi * np.cumsum(vib_hz) / SR)
    # 乐句首轻微 portamento：起音时从低 1.5 半音滑入
    glide = np.ones_like(loc)
    if first:
        glide = 2 ** (-1.5 / 12.0 * np.exp(-loc / 0.11))
    ph = 2 * np.pi * np.cumsum(f0 * vib * glide) / SR
    tone = np.zeros_like(loc)
    # 带限锯齿（1..10 次谐波，1/h 衰减）
    for h in range(1, 11):
        tone += (1.0 / h) * np.sin(h * ph + 0.1 * h)
    tone /= 2.2
    # 琴体 formant 共振（近似 F1/F2/F3 带通提升）
    body = (1.0 + 0.55 * np.sin(2 * np.pi * 480 * loc)
            + 0.30 * np.sin(2 * np.pi * 1180 * loc)
            + 0.16 * np.sin(2 * np.pi * 2600 * loc))
    # 柔和起音与尾音，连奏重叠
    env = (1.0 - np.exp(-loc / 0.055)) * np.exp(-1.1 * loc / max(dur, 0.1))
    audio[s0:s1] += amp * env * tone * body


def organ_pad(audio, duration):
    """温暖风琴垫：奇偶混合谐波 + 三路微失谐 + 慢速开合低通，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    voices = [
        (0.0, -7.0, 0.029, 0.2, 0.26),
        (2.0, 6.0, 0.023, 1.7, 0.20),
        (4.0, 11.0, 0.017, 3.4, 0.16),
    ]
    for deg0, detune, rate, phase, amp in voices:
        deg = deg0 + 0.72 * np.sin(2 * np.pi * rate * t + phase)
        f = pitch(deg) * 2 ** (detune / 1200.0)
        ph = 2 * np.pi * np.cumsum(f) / SR
        body = np.zeros_like(t)
        for h in range(1, 7):
            body += (1.0 / (h ** 1.1)) * np.sin(h * ph)
        cutoff = 700.0 + 320.0 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.012 * t + phase))
        a = 1.0 - np.exp(-2 * np.pi * cutoff / SR)
        filt = np.zeros_like(body)
        acc = 0.0
        for i in range(n):
            acc += float(a[i]) * (body[i] - acc)
            filt[i] = acc
        swell = 0.5 + 0.5 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.016 * t + phase))
        audio += amp * 0.10 * swell * filt


def pizzicato(audio, start, f0, amp):
    """拨弦低音：每乐句一次，非脉冲列车。"""
    dur = 1.5
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    tone = np.sin(2 * np.pi * f0 * loc) + 0.3 * np.sin(2 * np.pi * 2 * f0 * loc) \
           + 0.12 * np.sin(2 * np.pi * 3 * f0 * loc)
    audio[s0:s1] += amp * tone * np.exp(-3.2 * loc / dur)


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    organ_pad(audio, duration)

    ev = build_events(duration)
    for pos, f0, dur, si, first in ev:
        amp = 0.135 if si != 99 else 0.105
        violin_note(audio, pos, f0, dur, amp, first)

    # 拨弦低音：稀疏、每乐句一次，音高由 RS 决定
    bass_deg = [0, 4, 2, 5, 0, 3, 2, 4]
    t = 1.6
    k = 0
    while t < duration - 2.0:
        pizzicato(audio, t, pitch(bass_deg[k % len(bass_deg)] - 14), 0.075)
        gap = 2.6 + 0.9 * RS[k % len(RS)]
        t += gap
        k += 1

    # 极轻气声层
    rng = np.random.default_rng(SEED)
    air = one_pole_lp(rng.normal(size=n), 1600.0)
    t = np.arange(n) / SR
    audio += 0.0018 * air * (0.5 + 0.5 * np.sin(2 * np.pi * 0.009 * t + 0.4))

    fade = np.ones(n)
    fi, fo = int(0.8 * SR), int(2.2 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.18 * audio * fade) / 1.18
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())
    print(f"配乐生成: {path}  ({duration:.2f}s, B 利底亚, 歌唱性小提琴版)")
    print(f"  音符数 {len(ev)}，首 8 音: "
          f"{[(round(p, 2), round(f, 1)) for p, f, _, _, _ in ev[:8]]}")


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
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graph_coloring_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "graph_coloring_final.mp4"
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
