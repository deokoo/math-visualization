#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""柯西中值定理成片专用配乐 ——「FAREY-XyloCello-Cm」

与库内旧片在调性 / 音色 / 节奏结构三样上全部不同：
  - 调性：C 自然小调（C D E♭ F G A♭ B♭，C3=130.81），旧片只有 C 利底亚 / C 全音阶 / C 弗里几亚
  - 音色：木琴 xylophone（硬木短促 + 非谐波泛音 1:3.0:6.6:11.6）
         + 独奏大提琴（持续弓弦音，谐波 1..10 + 弓噪 + 5.1Hz 颤音，非已用过的弓弦 pad）
         + 指钹 finger cymbal（高频非谐波金属环 + 极快衰减）
  - 结构：法里数列 F_2 → F_8 阶数递增，既约分数生成事件间隔与音级（呼应"两斜率相等的有理比对"），
          97/8 分组重音（97=8×12+1，每 12 事件次重音、每 97 事件强重音），全程演进不循环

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
_FFMPEG_PREF = Path("C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")
FFMPEG = _FFMPEG_PREF if _FFMPEG_PREF.exists() else None
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 130.8128                              # C3
SCALE = [0, 2, 3, 5, 7, 8, 10]               # C natural minor
SEED = 1206
XYLO_RATIOS = (1.0, 3.0, 6.6, 11.6)          # 木琴条非谐波模态
CYM_RATIOS = (1.0, 2.71, 4.93, 7.34, 11.12)  # 指钹非谐波环

_BASE = Path("C:/Users/admin/WorkBuddy")


def discover_old_bgms():
    """广覆盖扫描库内旧片 wav，含 pde_bgm / plasma_bgm / chaos_bgm 等非标准命名。"""
    found = set()
    for pat in ("*/bgm*.wav", "*/*/bgm*.wav", "*/*/*/bgm*.wav",
                "*/*bgm.wav", "*/*/*bgm.wav"):
        for p in _BASE.glob(pat):
            found.add(p)
    for name in ("pde_bgm.wav", "plasma_bgm.wav", "chaos_bgm.wav",
                 "bgm_monkey_saddle.wav"):
        for pat in (f"*/{name}", f"*/*/{name}"):
            for p in _BASE.glob(pat):
                found.add(p)
    found.discard(BGM)
    return sorted(found)


OLD_BGMS = discover_old_bgms()


def farey(n: int):
    """阶数 n 的法里数列：0/1 与 1/1 之间所有分母 <= n 的既约分数。"""
    a, b, c, d = 0, 1, 1, n
    seq = [(a, b)]
    while c <= n:
        seq.append((c, d))
        k = (n + b) // d
        a, b, c, d = c, d, k * c - a, k * d - b
    return seq


def pitch(deg, octave=0):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE) + octave)
    return ROOT * 2 ** (semi / 12)


def xylophone(f0, loc, amp):
    """木琴：硬木短促起音 + 非谐波泛音 [1,3.0,6.6,11.6] + 快衰减。"""
    env = (1.0 - np.exp(-loc / 0.0011)) * np.exp(-loc * 8.2)
    out = np.zeros_like(loc)
    for k, ratio in enumerate(XYLO_RATIOS, start=1):
        out += (1.0 / k ** 1.08) * np.sin(2 * np.pi * f0 * ratio * loc + 0.23 * k)
    return amp * env * out / 1.85


def cello(f0, loc, amp):
    """独奏大提琴：谐波 1..10 + 弓噪 + 慢起音 + 5.1Hz 颤音，持续音。"""
    env = (1.0 - np.exp(-loc / 0.17)) * np.exp(-loc * 0.31)
    vibr = 1.0 + 0.0042 * np.sin(2 * np.pi * 5.1 * loc + 0.7)
    out = np.zeros_like(loc)
    for k in range(1, 11):
        formant = 1.0 + 0.35 * np.exp(-((k - 3.0) / 1.6) ** 2) \
                      + 0.18 * np.exp(-((k - 6.0) / 2.1) ** 2)
        out += formant / k ** 1.18 * np.sin(2 * np.pi * f0 * k * vibr * loc + 0.17 * k)
    return amp * env * out / 3.1


def finger_cymbal(loc, amp, rng):
    """指钹：高频非谐波环 + 极快衰减 + 轻微金属噪声。"""
    env = (1.0 - np.exp(-loc / 0.00055)) * np.exp(-loc * 24.0)
    out = np.zeros_like(loc)
    for k, ratio in enumerate(CYM_RATIOS, start=1):
        out += (1.0 / k ** 1.15) * np.sin(2 * np.pi * 2980.0 * ratio * loc + 0.37 * k)
    noise = rng.normal(size=len(loc))
    h = np.zeros_like(noise)
    lp = 0.0
    for i, v in enumerate(noise):
        lp += 0.42 * (v - lp)
        h[i] = v - lp  # 一阶高通，去掉低频噪声
    return amp * env * (out / 2.6 + 0.16 * h)


def one_pole_lp(x, cutoff, sr=SR):
    """一阶低通；cutoff 可为标量或逐样本数组（数组时用 float(a[i])）。"""
    y = np.empty_like(x)
    prev = 0.0
    is_arr = np.ndim(cutoff) > 0
    a = np.asarray(cutoff) if is_arr else None
    for i in range(len(x)):
        c = float(a[i]) if is_arr else float(cutoff)
        alpha = 1.0 / (1.0 + sr / (2.0 * np.pi * max(c, 20.0)))
        prev += alpha * (x[i] - prev)
        y[i] = prev
    return y


def add_note(audio, start, dur, fn, *args):
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    audio[s0:s1] += fn(*args, loc)


def make_bgm(duration: float, path: Path) -> None:
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    bright = np.zeros(n, dtype=np.float64)   # 单独的低通扫频层（木琴）
    rng = np.random.default_rng(SEED)

    # 法里数列阶数递增：F_2 -> F_8，生成事件间隔与音级，全程不循环
    raw = []
    for order in range(2, 9):
        for p, q in farey(order)[1:]:
            frac = p / q
            deg = (p * 5 + q * 3) % 7
            gap = 0.16 + 0.30 * frac
            raw.append((deg, frac, gap))
    total_gap = sum(e[2] for e in raw)
    scale = (duration - 0.95) / total_gap

    pos = 0.42
    idx = 0
    for deg, frac, gap in raw:
        step = gap * scale
        if pos > duration - 0.55:
            break
        # 97/8 分组重音：97 = 8*12 + 1，每 12 事件次重音、每 97 事件强重音
        sub_accent = (idx % 12 == 0)
        strong_accent = (idx % 97 == 0)
        # 木琴：音级由既约分数分子分母推进，高两个八度
        add_note(bright, pos, 0.85,
                 lambda f, a, loc_: xylophone(f, loc_, a),
                 pitch(deg, 2) * (1.0 + 0.06 * frac), 0.052)
        # 大提琴：每 11 事件一次持续音，长音跨越后续多个木琴事件
        if idx % 11 == 0:
            cdeg = (deg + 4) % 7
            cdur = 2.0 + 1.6 * frac
            add_note(audio, pos, min(cdur, duration - pos),
                     lambda f, a, loc_: cello(f, loc_, a),
                     pitch(cdeg, 0), 0.033)
        # 指钹：分组重音
        if sub_accent or strong_accent:
            add_note(audio, pos, 0.32,
                     lambda a, loc_: finger_cymbal(loc_, a, rng),
                     0.024 if strong_accent else 0.013)
        pos += step
        idx += 1

    # 逐样本 cutoff 数组：随法里阶数升高（时间推进）从 7200Hz 收到 3600Hz
    t = np.arange(n) / SR
    cutoff = 7200.0 - 3600.0 * (t / max(duration, 1e-6))
    audio += one_pole_lp(bright, cutoff, SR)

    # 缓慢演进的呼吸包络（不循环、不分页静默）
    audio *= 0.88 + 0.12 * np.sin(2 * np.pi * 0.053 * t + 0.6) ** 2

    fi, fo = int(0.65 * SR), int(1.35 * SR)
    audio[:fi] *= np.linspace(0, 1, fi)
    audio[-fo:] *= np.linspace(1, 0, fo)
    audio += 0.00016 * rng.normal(size=n)
    audio /= max(1e-9, float(np.max(np.abs(audio))))
    audio *= 0.74
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())
    print(f"BGM（FAREY-XyloCello-Cm）: {path} ({duration:.1f}s, {idx} 个法里事件)")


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
        print(f"  vs {old.parent.name}/{old.stem:20s}: {cos:+.4f}")
    print(f"  共检验 {len(OLD_BGMS)} 部旧片，最大 |cos| = {worst:.4f} "
          f"({worst_name}) → {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        HERE / "media/videos/cauchy_mvt_scene/1350p30/CauchyMVT.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        _OLD / "cauchy_mvt_final.mp4"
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
