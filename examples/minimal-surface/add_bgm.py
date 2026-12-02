#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""悬链面成片专用配乐 ——「CATENARY-BowlBbm」

与库内旧片三要素全不同：
  - 调性：Bb 自然小调 / Bb2=116.54（Bb C D Eb F G Ab）。旧片只有 Bb 大调、
    Bb 多利亚、Bb 吕底亚属、B 旋律小调、B 洛克里亚、C# 自然小调——自然小调未用。
  - 音色：颂钵（非谐波金属持续音 [1, 2.7, 4.2]，长衰减）+ 弓拉吉他
    （谐波持续音 + 泛音 + 弓噪声 + 5.1Hz 颤音）+ 低音鼓；三者均未用过。
  - 结构：Recamán 序列 a(n)=a(n-1)-n 若正且未用否则 +n 生成事件间隔与音级，
    83/8 分组重音，全程演进不循环。seed 1204。

用法：python add_bgm.py [input.mp4] [output.mp4]
"""
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe",
               Path("C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 116.5409                       # Bb2
SCALE = [0, 2, 3, 5, 7, 8, 10]        # Bb 自然小调
SEED = 1204

_BASE = Path("C:/Users/admin/WorkBuddy")


def discover_old_bgms():
    found = set()
    patterns = ["*/bgm*.wav", "*/*/bgm*.wav", "*/*/*bgm*.wav",
                "*/*/*/*bgm*.wav", "*/*/*/*/*bgm*.wav"]
    for pat in patterns:
        for d in _BASE.glob(pat):
            found.add(d)
    for d in _OLD.glob("manim_*/bgm.wav"):
        found.add(d)
    found.discard(BGM)
    # 排除本片自身的 wav（工作区脚本目录与仓库示例目录），避免自匹配 cos=1.0
    found = {p for p in found
             if "minimal_surface" not in str(p).lower()
             and "minimal-surface" not in str(p).lower()}
    return sorted(found)


OLD_BGMS = discover_old_bgms()


def recaman(count: int):
    seq = [0]
    used = {0}
    for k in range(1, count + 1):
        v = seq[-1] - k
        if v > 0 and v not in used:
            seq.append(v)
            used.add(v)
        else:
            v = seq[-1] + k
            seq.append(v)
            used.add(v)
    return seq


RECAMAN = recaman(256)


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12)


def one_pole_lp(x, a):
    """一阶低通；a 为数组时循环内 float(a[i])（不可直接用于向量化）。"""
    y = np.empty_like(x)
    prev = 0.0
    is_arr = hasattr(a, "__len__")
    for i in range(len(x)):
        ai = float(a[i]) if is_arr else float(a)
        prev += ai * (float(x[i]) - prev)
        y[i] = prev
    return y


def singing_bowl(f0, loc, amp):
    """颂钵：非谐波金属分音 [1, 2.7, 4.2]，慢起音、长衰减、轻微拍频。"""
    env = (1.0 - np.exp(-loc / 0.42)) * np.exp(-loc * 0.52)
    out = np.zeros_like(loc)
    for k, r in enumerate((1.0, 2.7, 4.2)):
        det = 0.29 + 0.23 * k
        out += (1.0 / r ** 0.78) * np.sin(
            2 * np.pi * f0 * r * loc + 0.31 * r + 2 * np.pi * det * loc)
    return amp * env * out / 2.35


def bowed_guitar(f0, loc, amp, rng):
    """弓拉吉他：谐波持续音 + 泛音 + 弓噪声 + 5.1Hz 颤音；一阶低通扫频。"""
    env = (1.0 - np.exp(-loc / 0.26)) * np.exp(-loc * 0.45)
    vib = 1.0 + 0.0038 * np.sin(2 * np.pi * 6.3 * loc)
    phase = 2 * np.pi * np.cumsum(f0 * vib) / SR
    tone = np.zeros_like(loc)
    for k in range(1, 7):
        tone += (1.0 / k) * np.sin(k * phase + 0.17 * k)
    noise = rng.normal(size=len(loc))
    # cutoff 作为数组传入：随时间从 1900Hz 降到 850Hz
    cutoff = 1900.0 - 1050.0 * np.clip(loc / 2.4, 0.0, 1.0)
    a = np.clip(1.0 - np.exp(-2 * np.pi * cutoff / SR), 0.0, 1.0)
    bow = one_pole_lp(noise, a)
    return amp * env * (0.72 * tone / 1.8 + 0.28 * bow)


def low_drum(loc, amp, rng):
    """低音鼓：下滑正弦 + 低通噪声。"""
    env = np.exp(-loc * 7.6)
    sweep = np.sin(2 * np.pi * np.cumsum(112.0 - 66.0 * loc) / SR) * env
    noise = rng.normal(size=len(loc))
    y = one_pole_lp(noise, 0.14)
    return amp * (0.79 * sweep + 0.21 * y * env)


def add_note(audio, start, dur, fn, *args):
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    audio[s0:s1] += fn(*args, loc)


def make_bgm(duration: float, path: Path) -> None:
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)

    t = np.arange(n) / SR
    drift = 0.55 + 0.45 * np.sin(2 * np.pi * 0.031 * t + 0.4) ** 2
    audio += 0.009 * drift * np.sin(2 * np.pi * ROOT / 2 * t)

    pos, idx = 0.14, 0
    while pos < duration - 2.0:
        term = RECAMAN[idx % len(RECAMAN)]
        gap = 0.32 + 0.045 * (term % 11) + 0.020 * ((idx % 5) - 2)
        deg = term % 7
        # 颂钵：隔一个事件进入，分音长衰减
        if idx % 2 == 0:
            add_note(audio, pos, 2.6,
                     lambda f, a, loc_: singing_bowl(f, loc_, a),
                     pitch(deg) * (2 if idx % 9 == 0 else 1), 0.031)
        # 弓拉吉他：每个事件一条持续音，音区随事件缓慢上移
        add_note(audio, pos + 0.04, 1.55,
                 lambda f, a, r, loc_: bowed_guitar(f, loc_, a, r),
                 pitch((deg + 2) % 7) * (2 if idx % 7 == 0 else 1), 0.020, rng)
        # 83/8 分组重音 + Recamán 小敲击
        if idx % 83 == 0:
            add_note(audio, pos, 0.46,
                     lambda a, r, loc_: low_drum(loc_, a, r), 0.055, rng)
        elif term % 9 == 4:
            add_note(audio, pos + 0.14, 0.25,
                     lambda a, r, loc_: low_drum(loc_, a, r), 0.015, rng)
        pos += gap
        idx += 1

    # 高频柔化 + 低频清理
    spec = np.fft.rfft(audio)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec *= 1.0 / (1.0 + (freqs / 5600.0) ** 4)
    spec *= 1.0 / (1.0 + (52.0 / np.maximum(freqs, 1.0)) ** 2)
    audio = np.fft.irfft(spec, n)

    audio *= 0.88 + 0.12 * np.sin(2 * np.pi * 0.041 * t + 0.7) ** 2
    fi, fo = int(0.7 * SR), int(1.4 * SR)
    audio[:fi] *= np.linspace(0, 1, fi)
    audio[-fo:] *= np.linspace(1, 0, fo)
    audio += 0.00014 * rng.normal(size=n)
    audio /= max(1e-9, float(np.max(np.abs(audio))))
    audio *= 0.73
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())
    print(f"BGM（CATENARY / Bb 自然小调）: {path} ({duration:.1f}s, {idx} events)")


def _load_mono(path: Path, limit_s=6.0):
    with wave.open(str(path), "rb") as wf:
        n = min(wf.getnframes(), int(SR * limit_s))
        raw = wf.readframes(n)
    return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0


def verify(path: Path):
    step = 8
    x = _load_mono(path)[::step]
    print("\n[配乐差异检验]")
    worst = 0.0
    worst_name = ""
    for old in OLD_BGMS:
        y = _load_mono(old)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), old.name
        print(f"  vs {old.parent.name}/{old.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(OLD_BGMS)} 部旧片，最大 |cos| = {worst:.4f} "
          f"（{worst_name}）→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（跳过 <0.4s）: {peak:.3f}  "
          f"→ {'无循环' if peak < 0.8 else '需检查'}")
    return worst, peak


def get_duration(video: Path) -> float:
    out = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(video)],
                         capture_output=True, text=True, errors="ignore")
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out.stderr)
    if not m:
        raise RuntimeError("无法读取视频时长")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    if len(sys.argv) > 1:
        src = Path(sys.argv[1])
    else:
        defaults = [
            HERE.parent / "media/videos/minimal_surface_scene/1350p30/MinimalSurface.mp4",
            HERE / "media/videos/minimal_surface_scene/1350p30/MinimalSurface.mp4",
            HERE.parent / "media/videos/preview_scene/676p30/MinimalSurface.mp4",
            HERE / "media/videos/preview_scene/676p30/MinimalSurface.mp4",
        ]
        src = next((p for p in defaults if p.exists()), defaults[0])
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        HERE.parent / "minimal_surface_final.mp4"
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
