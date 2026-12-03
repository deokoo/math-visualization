#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""火箭发射动力学 —— 追加「星舰发射」管弦史诗配乐（ASCENT-CatalanAMaj）

在已完成的写实轰鸣（ROCKET-RumbleBurn）底层之上叠加一段原创管弦史诗音乐。
三要素全部避开库内 44 部旧片：
  调性  A 大调（旧片只有 A 小调五声 / A 和声小调）
  音色  弦乐群 pad + 定音鼓滚奏 + 铜管三层 + 钹渐强 + 管风琴 pedal（全新组合）
  结构  Catalan 数生成事件间隔与音级 + 107/8 分组重音（全新生成规则）
全程随发射物理进程（点火 → max-Q → 熄火）演进，不循环。

用法：python add_starship_music.py [input_silent.mp4] [output.mp4]
"""
import hashlib
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe"]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())

SR = 44100
SEED = 1210
RUMBLE = HERE / "bgm.wav"          # 现有写实轰鸣底层
MUSIC = HERE / "starship_music.wav"  # 新生成星舰音乐层
MIX = HERE / "rocket_starship_mix.wav"  # 混合后的最终音轨
LOGFILE = HERE / "starship_music_run.log"
LOGS = []


def log(msg=""):
    print(msg)
    LOGS.append(str(msg))


def flush_log():
    LOGFILE.write_text("\n".join(LOGS) + "\n", encoding="utf-8")
    log(f"实测日志已写入: {LOGFILE}")


def norm(x):
    return x / (np.std(x) + 1e-9)


def one_pole_lp(x, cutoff):
    a = 1.0 - np.exp(-2.0 * np.pi * np.asarray(cutoff, dtype=float) / SR)
    y = np.zeros_like(x, dtype=np.float64)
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


def bandpass(x, lo, hi):
    return one_pole_lp(x, hi) - one_pole_lp(x, lo)


# A 大调音阶（两个八度），A3=220Hz
SCALE = [220.00, 246.94, 277.18, 293.66, 329.63, 369.99, 415.30,
         440.00, 493.88, 554.37, 587.33, 659.25, 739.99, 830.61]


def catalan(k):
    """Catalan 数 C_k = 1/(k+1) * binom(2k,k)。"""
    from math import comb
    return comb(2 * k, k) // (k + 1)


def add_string_note(buf, start, dur, freq, amp, rng):
    """弦乐群：5 路微失谐锯齿谐波叠加 + 弓噪声 + 颤音 + 慢起长衰。"""
    s0 = int(start * SR)
    s1 = min(int((start + dur) * SR), len(buf))
    if s1 <= s0:
        return
    tt = np.arange(s1 - s0) / SR
    wave = np.zeros(len(tt), dtype=np.float64)
    for k in range(5):
        det = 1.0 + (k - 2) * 0.0021 + 0.0009 * np.sin(2 * np.pi * 0.11 * tt + k)
        ph = 2 * np.pi * freq * det * tt
        for h, ha in ((1, 1.00), (2, 0.50), (3, 0.33), (4, 0.25)):
            wave += ha * np.sin(h * ph + 0.3 * k)
    wave /= 5.0
    wave += 0.035 * norm(one_pole_lp(rng.normal(size=len(tt)), 2600.0))
    wave *= 1.0 + 0.013 * np.sin(2 * np.pi * 4.7 * tt + 0.5)   # 颤音
    env = (1.0 - np.exp(-tt / 0.22)) * np.exp(-tt / (dur * 0.62))
    buf[s0:s1] += amp * env * wave


def add_brass_note(buf, start, dur, freq, amp, rng):
    """铜管三层：锯齿主音 + 五度叠层 + 弱音器带通 + 弱颤音。"""
    s0 = int(start * SR)
    s1 = min(int((start + dur) * SR), len(buf))
    if s1 <= s0:
        return
    tt = np.arange(s1 - s0) / SR
    ph = 2 * np.pi * freq * tt
    wave = sum(np.sin(h * ph) / h for h in range(1, 9))
    wave += 0.5 * sum(np.sin(h * 1.5 * ph) / h for h in range(1, 6))
    wave += 0.12 * norm(bandpass(rng.normal(size=len(tt)), 900.0, 3200.0))
    wave = bandpass(wave, 180.0, 3800.0)   # 弱音器
    env = (1.0 - np.exp(-tt / 0.055)) * np.exp(-tt / (dur * 0.55))
    wave *= 1.0 + 0.009 * np.sin(2 * np.pi * 5.3 * tt + 1.1)
    buf[s0:s1] += amp * env * norm(wave)


def add_timpani(buf, start, amp, freq, rng):
    """定音鼓：下滑音 + 皮膜非谐波泛音 [1,1.5,2.1,2.9] + 噪声瞬态。"""
    s0 = int(start * SR)
    s1 = min(int((start + 0.6) * SR), len(buf))
    if s1 <= s0:
        return
    tt = np.arange(s1 - s0) / SR
    f = freq * (1.0 + 0.16 * np.exp(-tt / 0.045))
    ph = 2 * np.pi * np.cumsum(f) / SR
    wave = (np.sin(ph) + 0.45 * np.sin(1.5 * ph) + 0.30 * np.sin(2.1 * ph)
            + 0.16 * np.sin(2.9 * ph))
    wave += 0.22 * norm(bandpass(rng.normal(size=len(tt)), 200.0, 900.0)) \
        * np.exp(-tt * 22.0)
    env = (1.0 - np.exp(-tt / 0.002)) * np.exp(-tt * 5.2)
    buf[s0:s1] += amp * env * wave


def add_cymbal_swell(buf, start, dur, amp, rng):
    """钹渐强：带通噪声 + 半正弦包络。"""
    s0 = int(start * SR)
    s1 = min(int((start + dur) * SR), len(buf))
    if s1 <= s0:
        return
    tt = np.arange(s1 - s0) / SR
    filt = bandpass(rng.normal(size=len(tt)), 3500.0, 9500.0)
    env = np.sin(np.pi * tt / dur) ** 1.6
    buf[s0:s1] += amp * env * norm(filt)


def make_music(duration):
    n = int(SR * duration)
    t = np.arange(n) / SR
    rng = np.random.default_rng(SEED)
    out = np.zeros(n, dtype=np.float64)
    rel = 17.5   # 熄火时刻

    # ---- L1 管风琴 pedal 低音（A2=110Hz，整数谐波 + 微失谐）----
    pedal = np.zeros(n, dtype=np.float64)
    for h, amp in ((1, 1.00), (2, 0.44), (3, 0.26), (4, 0.16), (5, 0.10), (6, 0.06)):
        det = 1.0 + 0.0013 * np.sin(2 * np.pi * 0.073 * t + h * 0.7)
        pedal += amp * np.sin(2 * np.pi * 110.0 * h * det * t + 0.35 * h)
    e1 = (1.0 - np.exp(-t / 0.9)) * np.where(
        t > rel, np.clip(1.0 - (t - rel) / 2.4, 0.0, 1.0), 1.0)
    out += 0.085 * e1 * pedal

    # ---- L2 弦乐群和弦垫：A 大调三和弦逐乐句移调（慢起）----
    chord_roots = [0, 5, 3, 4, 0, 5, 2, 4]   # A / D / C# / E / A / D / B / E 级
    n_phr = 8
    for j in range(n_phr):
        st = 1.2 + j * (duration - 3.0) / n_phr
        dur = min((duration - 2.0) / n_phr * 1.9, duration - st - 0.2)
        if dur <= 0.1:
            continue
        root = chord_roots[j % len(chord_roots)]
        for deg in (root, (root + 2) % 7, (root + 4) % 7):
            add_string_note(out, st, dur, SCALE[deg], 0.042, rng)

    # ---- L3 Catalan 数驱动的铜管 / 定音鼓事件 + 107/8 分组重音 ----
    ev = []
    pos = 2.0
    k = 0
    while pos < 17.2:
        c = catalan(k % 8 + 2)                    # 2,5,14,42,132,429,1430,4862
        prog = float(np.clip((pos - 2.0) / 15.5, 0.0, 1.0))
        gap = (c % 7 + 1) * 0.22 * (1.0 - 0.42 * prog)   # 随加速度变密
        gap += rng.uniform(-0.04, 0.06)           # 抖动，避免自相关峰
        pos += gap
        if pos >= 17.4:
            break
        deg = c % 14
        # 107/8：每 107 个八分音符（0.155s）为一组，Catalan 数为组内重音位
        slot = int(pos / 0.155) % 107
        accent = slot in (2, 5, 14, 42, 107 - 14, 107 - 5)
        ev.append((pos, deg, accent, prog))
        k += 1

    for i, (p, deg, accent, prog) in enumerate(ev):
        amp = 0.055 + 0.035 * prog + (0.022 if accent else 0.0)
        add_brass_note(out, p, 0.42 + 0.35 * (1 - prog), SCALE[deg], amp, rng)
        if accent or i % 3 == 0:
            add_timpani(out, p, 0.085 + 0.055 * prog,
                        90.0 + 26.0 * (deg % 5), rng)

    log(f"Catalan 事件: {len(ev)} 次，间隔随进程变密（首 {ev[0][0]:.2f}s / "
        f"末 {ev[-1][0]:.2f}s），107/8 重音 {sum(1 for e in ev if e[2])} 次")

    # ---- L4 钹渐强：点火 / max-Q / 熄火三个节点 ----
    add_cymbal_swell(out, 1.8, 1.6, 0.032, rng)
    add_cymbal_swell(out, 8.6, 2.2, 0.042, rng)
    add_cymbal_swell(out, 17.4, 1.8, 0.038, rng)

    # ---- 包络 + 软限幅 + 归一 ----
    fade = np.ones(n)
    fi, fo = int(0.8 * SR), int(1.6 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    out = np.tanh(1.45 * out * fade) / 1.45
    peak = np.max(np.abs(out)) + 1e-12
    out = 0.80 * out / peak
    log(f"星舰音乐层：RMS {np.sqrt(np.mean(out ** 2)):.4f}，峰值归一 0.80")

    with wave.open(str(MUSIC), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((out * 32767).astype(np.int16).tobytes())
    log(f"星舰音乐层生成: {MUSIC}")
    return out


def load_wav(path):
    with wave.open(str(path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def mix_audio(dur):
    rumble = load_wav(RUMBLE)
    music = load_wav(MUSIC)
    n = min(len(rumble), len(music), int(SR * dur))
    mixed = 0.72 * rumble[:n] + 0.82 * music[:n]   # 轰鸣作底层，音乐在上
    mixed = np.tanh(1.25 * mixed) / 1.25
    mixed = 0.86 * mixed / (np.max(np.abs(mixed)) + 1e-12)
    with wave.open(str(MIX), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((mixed * 32767).astype(np.int16).tobytes())
    log(f"叠加混音：轰鸣 ×0.72 + 星舰音乐 ×0.82 → {MIX}")
    return mixed


_BASE = Path("C:/Users/admin/WorkBuddy")
_SELF_TOKENS = ("rocket_ascent", "rocket-ascent")
_SKIP_DIRS = {"media", ".git", "__pycache__", "node_modules",
              "_ref_frames", ".workbuddy", "site-packages", "venv"}


def discover_old_bgms():
    self_hashes = {hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (RUMBLE, MUSIC, MIX) if p.exists()}
    found = set()
    for dirpath, dirnames, filenames in os.walk(_BASE):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for fn in filenames:
            if fn.lower().endswith(".wav") and "bgm" in fn.lower():
                found.add(Path(dirpath) / fn)
    out = []
    for p in found:
        if any(tok in str(p).lower() for tok in _SELF_TOKENS):
            continue
        try:
            if hashlib.sha256(p.read_bytes()).hexdigest() in self_hashes:
                continue
        except OSError:
            continue
        out.append(p)
    return sorted(out)


def verify(path, label):
    step = 8
    x = load_wav(path)[::step]
    log(f"\n[{label} 差异检验]")
    worst, worst_name = 0.0, ""
    for p in discover_old_bgms():
        try:
            y = load_wav(p)[::step]
        except Exception as exc:
            log(f"  vs {p.name}: 跳过（{exc}）")
            continue
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), p.parent.name + "/" + p.name
        if abs(cos) > 0.03:
            log(f"  vs {p.parent.name}/{p.stem:26s}: {cos:+.4f}")
    log(f"  共检验旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
        f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    log(f"  自身自相关峰（跳过 <0.4s）: {peak:.4f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        HERE / "media/videos/rocket_scene/1350p30/Rocket.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "rocket_ascent_final.mp4"
    if not src.exists():
        raise SystemExit(f"找不到输入视频: {src}")
    dur = get_duration(src)
    log(f"视频时长: {dur:.2f}s")
    if not RUMBLE.exists():
        raise SystemExit(f"找不到写实轰鸣底层: {RUMBLE}")

    make_music(dur)
    w1, p1 = verify(MUSIC, "星舰音乐层")
    mix_audio(dur)
    w2, p2 = verify(MIX, "叠加混音轨")
    if not (w1 < 0.1 and p1 < 0.8 and w2 < 0.1 and p2 < 0.8):
        raise AssertionError("差异或无循环检验未通过")

    cmd = [str(FFMPEG), "-y", "-loglevel", "error",
           "-i", str(src), "-i", str(MIX),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    log(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.1f} MB)")
    flush_log()


if __name__ == "__main__":
    main()
