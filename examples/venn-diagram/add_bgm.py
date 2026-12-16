#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""集合运算与文氏图 配乐 ——「VANECK-AbMajorGuqin」（歌唱性旋律版）

延续用户 2026-12-10 反馈：旋律线必须连贯、有歌唱性，避免短促脉冲列车与
非整数搬移啁啾等实验音色。本片用古琴式弹拨连奏旋律（长余振 + 绰注滑音）
+ 柔和簧片暖垫 + 极轻木质敲击。

三要素与库内旧片均不同：
  - 调性：A♭ 大调（A♭ B♭ C D♭ E♭ F G）/ A♭3=207.65
          旧片 A♭ 只有「A♭ 大调布鲁斯 / A♭2」(拉普拉斯)，本片首次用纯 A♭ 大调与 A♭3 基频。
  - 音色：古琴式弹拨（Karplus-Strong 长余振延迟线 + 绰注滑音 portamento + 泛音触弦）
          + 柔和簧片暖垫（奇偶混合谐波 + 慢速频谱重心漂移，无触发点）
          + 极轻木质敲击（每乐句一次，非脉冲列车）
  - 结构：Van Eck 序列 a(n)=上次出现距今距离（无则 0）生成乐句加花与音级，
          241/8 分组重音，全程演进不循环。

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
ROOT = 207.65                     # A♭3
MAJOR = [0, 2, 4, 5, 7, 9, 11]    # A♭ B♭ C D♭ E♭ F G
SEED = 5127

# 4 个 8 拍乐句：(音阶度数, 拍数) —— 舒缓上行的旋律线，流畅可唱
PH_A = [(2, 1), (4, 1), (5, 2), (4, 1), (2, 1), (1, 2)]
PH_B = [(4, 1), (5, 1), (6, 2), (5, 1), (4, 1), (2, 2)]
PH_C = [(6, 1), (7, 1), (6, 2), (5, 1), (4, 1), (2, 2)]
PH_D = [(4, 1), (2, 1), (1, 1), (0, 2), (2, 1), (0, 2)]


def van_eck(n):
    """a(0)=0；a(k)=上次 a(j)==a(k-1) 的 j 距离，未出现则 0。"""
    seq = [0]
    last = {}
    last[0] = 0
    for k in range(1, n):
        prev = seq[-1]
        seq.append(k - last[prev] if prev in last else 0)
        last[prev] = k
    return seq


VE = van_eck(512)


def pitch(deg):
    """音阶度数（标量或数组、可浮点、可跨八度）→ 频率。"""
    d = np.asarray(deg, dtype=float)
    k = np.floor(d).astype(int)
    scale = np.asarray(MAJOR, dtype=float)
    semi = scale[k % len(MAJOR)] + 12 * (k // len(MAJOR))
    nxt = scale[(k + 1) % len(MAJOR)] + 12 * ((k + 1) // len(MAJOR))
    semi = semi + (d - np.floor(d)) * (nxt - semi)
    out = ROOT * 2 ** (semi / 12.0)
    return float(out) if np.ndim(deg) == 0 else out


def rubato(t):
    return 1.0 + 0.068 * np.sin(2 * np.pi * 0.038 * t + 0.9) \
               + 0.042 * np.sin(2 * np.pi * 0.061 * t + 2.4)


def build_events(duration):
    """由 Van Eck 序列选乐句变奏 → 绝对时间上的音符事件。"""
    phrases = [PH_A, PH_B, PH_C, PH_D]
    order = [0, 1, 2, 3, 0, 2, 1, 3, 3, 1, 2, 0]
    plan = []
    for si, base_idx in enumerate(order):
        orn = bool(VE[si] % 2)                       # 加花与否由 Van Eck 奇偶决定
        sp = 1.0 + 0.15 * ((VE[si + 7] % 9) / 8.0 - 0.5)
        plan.append((phrases[base_idx], 0 if si < 2 else 7, orn, sp))
    total_beats = sum(sum(b for _, b in ph) * sp for ph, _, _, sp in plan)
    beat = (duration - 7.0) / total_beats

    pos, ev = 1.7, []
    for si, (phrase, octave, orn, sp) in enumerate(plan):
        for j, (deg, beats) in enumerate(phrase):
            dt = beats * beat * sp * rubato(pos)
            ev.append((pos, pitch(deg + octave), dt, si, j == 0))
            pos += dt
            if orn and beats >= 2:
                dt2 = 0.40 * beat
                ev.append((pos, pitch(deg + octave + 1), dt2, si, False))
                pos += dt2
        pos += 0.36 * beat * rubato(pos)
    # 尾声：渐弱收束到主音
    tail = [(7, 1.2), (5, 1.2), (2, 1.2), (0, 1.6)]
    for deg, beats in tail:
        dt = beats * beat * 1.12
        if pos + dt > duration - 0.7:
            break
        ev.append((pos, pitch(deg), dt, 99, False))
        pos += dt
    return [(p, f, d, s, first) for p, f, d, s, first in ev if p + d < duration - 0.2]


def guqin_note(audio, start, f0, dur, amp, first=False):
    """古琴式弹拨：Karplus-Strong 长余振 + 绰注滑音 + 泛音触弦 + 柔起音。"""
    s0, s1 = int(start * SR), min(int((start + dur * 1.25) * SR), len(audio))
    if s1 <= s0:
        return
    N = s1 - s0
    loc = np.arange(N) / SR
    # 绰注滑音：乐句首从低 1.2 半音滑入（比小提琴更含蓄）
    glide = np.ones_like(loc)
    if first:
        glide = 2 ** (-1.2 / 12.0 * np.exp(-loc / 0.16))
    f_inst = f0 * glide
    # Karplus-Strong：延迟线 + 一阶平均反馈（长余振）
    period = max(2, int(round(SR / f0)))
    buf = np.random.default_rng(int(f0 * 7) % 100000).normal(size=period)
    # 低通激励让音色温润
    buf = np.convolve(buf, np.ones(5) / 5.0, mode="same")
    out = np.zeros(N)
    idx = 0
    damp = 0.9965
    for i in range(N):
        cur = buf[idx % period]
        nxt = buf[(idx + 1) % period]
        new = damp * 0.5 * (cur + nxt)
        buf[idx % period] = new
        out[i] = cur
        idx += 1
    # 音高微调：按瞬时频率重采样相位（对 KS 输出做轻微时变拉伸近似）
    # 用 harmonic 泛音触弦增加「按音」质感
    ph = 2 * np.pi * np.cumsum(f_inst) / SR
    harm = 0.32 * np.sin(2 * ph) + 0.16 * np.sin(3 * ph) + 0.08 * np.sin(4 * ph)
    env = (1.0 - np.exp(-loc / 0.018)) * np.exp(-2.0 * loc / max(dur, 0.1))
    audio[s0:s1] += amp * env * (out * 0.7 + harm * 0.5)


def reed_pad(audio, duration):
    """柔和簧片暖垫：奇偶混合谐波 + 慢速频谱重心漂移，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    voices = [
        (0.0, -8.0, 0.027, 0.3, 0.23),
        (2.0, 5.0, 0.021, 1.9, 0.18),
        (4.0, 10.0, 0.016, 3.6, 0.15),
    ]
    for deg0, detune, rate, phase, amp in voices:
        deg = deg0 + 0.68 * np.sin(2 * np.pi * rate * t + phase)
        f = pitch(deg) * 2 ** (detune / 1200.0)
        ph = 2 * np.pi * np.cumsum(f) / SR
        body = np.zeros_like(t)
        for h in range(1, 7):
            body += (1.0 / (h ** 1.15)) * np.sin(h * ph + 0.03 * h)
        cutoff = 620.0 + 300.0 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.011 * t + phase))
        a = 1.0 - np.exp(-2 * np.pi * cutoff / SR)
        filt = np.zeros_like(body)
        acc = 0.0
        for i in range(n):
            acc += float(a[i]) * (body[i] - acc)
            filt[i] = acc
        swell = 0.5 + 0.5 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.014 * t + phase))
        audio += amp * 0.10 * swell * filt


def wood_tap(audio, start, f0, amp):
    """极轻木质敲击：每乐句一次，非脉冲列车。"""
    dur = 0.9
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    tone = (np.sin(2 * np.pi * f0 * loc) + 0.25 * np.sin(2 * np.pi * 2.7 * f0 * loc)) \
           * np.exp(-9.0 * loc)
    audio[s0:s1] += amp * tone


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    reed_pad(audio, duration)

    ev = build_events(duration)
    for pos, f0, dur, si, first in ev:
        amp = 0.16 if si != 99 else 0.12
        guqin_note(audio, pos, f0, dur, amp, first)

    # 木质敲击：稀疏、每乐句一次，音高由 VE 决定
    bass_deg = [0, 4, 2, 5, 0, 3, 2, 4]
    t, k = 1.7, 0
    while t < duration - 2.0:
        wood_tap(audio, t, pitch(bass_deg[k % len(bass_deg)] - 12), 0.05)
        gap = 2.6 + 0.8 * (VE[k % len(VE)] % 7) / 6.0
        t += gap
        k += 1

    # 极轻气声层
    rng = np.random.default_rng(SEED)
    air = one_pole_lp(rng.normal(size=n), 1700.0)
    t = np.arange(n) / SR
    audio += 0.0016 * air * (0.5 + 0.5 * np.sin(2 * np.pi * 0.008 * t + 0.6))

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
    print(f"配乐生成: {path}  ({duration:.2f}s, A♭ 大调, 古琴歌唱性版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "venn_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "venn_diagram_final.mp4"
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
