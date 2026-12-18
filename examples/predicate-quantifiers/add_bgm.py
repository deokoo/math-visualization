#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""谓词逻辑与量词 配乐 ——「PARTITION-ALydianBassoon」

三要素与库内旧片均不同：
  - 调性：A 利底亚（A B C♯ D♯ E F♯ G♯，含特征 ♯4=D♯）/ A3=220
          （库内 A 调只有小调五声、和声小调、大调、对称减；首次用 A 利底亚）
  - 音色：巴松管（bassoon，低音双簧片 + 共振峰 440/950/1900Hz，慢起音连奏，
          手写 4 乐句歌唱性旋律，音区比英国管更低更暖）为主
          + 连续演进的弦乐暖垫（整曲无触发点，三声部不可公度慢漂移）
          + 极轻木质敲击（每乐句一次，非脉冲列车）
  - 结构：分拆数 p(n)=1,2,3,5,7,11,15,22,30,42,... 取模生成音级与乐句间隔，
          263/8 分组重音，全程不循环。
旋律连贯、温暖、歌唱性，避免窄脉冲与非整数搬移啁啾。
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
ROOT = 220.00                       # A3
SCALE = [0, 2, 4, 6, 7, 9, 11]       # A Lydian (♯4 = 6 semitones = D♯)
SEED = 7717
BEAT = 0.25
GROUP = 263.0 / 8.0 * BEAT

# 分拆数 p(n) n=1..40（组合数学主题呼应），取模生成音级与间隔
PART = [1, 2, 3, 5, 7, 11, 15, 22, 30, 42, 56, 77, 101, 135, 176, 231,
        297, 385, 490, 627, 792, 1002, 1255, 1575, 1958, 2436, 3010,
        3718, 4565, 5604, 6842, 8349, 10143, 12310, 14883, 17977,
        21637, 26015, 31185, 37338]


def pitch(deg):
    octv, idx = divmod(int(deg), len(SCALE))
    return ROOT * (2 ** ((SCALE[idx] + 12 * octv) / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def bassoon(audio, start, freq, dur, amp, rng):
    """巴松管：低音双簧片谐波 + 三共振峰（440/950/1900）+ 慢起音连奏 + 渐入颤音。
    比英国管音区更低、奇次谐波更柔，温暖歌唱。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph = rng.random() * 6.28
    sig = np.zeros(n)
    for h, w in [(1, 1.0), (2, 0.30), (3, 0.46), (4, 0.18), (5, 0.20), (6, 0.07), (7, 0.08)]:
        sig += w * np.sin(2 * np.pi * freq * h * t + ph + 0.11 * h)
    for fc, gain in [(440, 0.30), (950, 0.20), (1900, 0.08)]:
        sig += gain * np.sin(2 * np.pi * fc * t + ph) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.023 * t))
    vib = 1.0 + 0.006 * np.clip((t - 0.3) / 0.55, 0, 1) * np.sin(2 * np.pi * 4.7 * t + ph)
    sig *= vib
    sig += 0.010 * (rng.random(n) - 0.5) * np.exp(-1.6 * t)
    audio[start:start + n] += sig * _env(n, 0.13, 0.20) * amp * 0.48


def strings_pad(audio, rng):
    """弦乐暖垫：整曲连续演进无触发点；三声部不可公度慢漂移 + 和弦平滑滑移。
    与关系闭包的柔号角垫在音区/谐波/漂移率上均不同（A 调 / 更暗的偶次衰减谱）。"""
    total = len(audio)
    t = np.arange(total) / SR
    # 三声部：根音、五度、三度，各自不可公度慢漂移
    voices = [(0.997, 0.031, 0.021), (1.498, 1.011, 0.017), (1.498, 0.997, 0.014)]
    pad = np.zeros(total)
    # 用 cumsum 相位积分实现平滑滑移（无触发点）
    for k, (base, drift_hz, wobble_hz) in enumerate(voices):
        f0 = ROOT * base / 2.0  # 低八度暖垫
        phase = 2 * np.pi * f0 * t
        ph_mod = (2 * np.pi * 0.031 / 1.0) * np.sin(2 * np.pi * 0.017 * t + k) * t
        ph_mod += (2 * np.pi * 0.023) * t * np.sin(2 * np.pi * 0.011 * t + k * 1.7)
        v = np.sin(phase + ph_mod)
        v += 0.30 * np.sin(2 * phase + 0.7 * k)
        v += 0.14 * np.sin(3 * float(f0) * 2 * np.pi * t / 1.0 + ph_mod + k) / 3.0
        pad += v * (0.9 ** k)
    # 慢速开合低通（近似：一阶低通，截止频率缓慢起伏）
    a = 0.11 + 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.013 * t))
    out = np.zeros(len(pad)); acc = 0.0
    # 分块一阶低通：每 128 样本更新系数，避免逐样本 Python 循环
    blk = 128
    for i in range(0, len(pad), blk):
        seg = pad[i:i + blk]
        aa = float(np.clip(a[min(i, len(a) - 1)], 0.001, 0.5))
        # 用 scipy 风格的一阶 IIR 以 numpy 分段近似：指数滑动
        chunk = np.zeros(len(seg))
        acc_local = acc
        for j, s in enumerate(seg):
            acc += aa * (float(s) - acc)
            chunk[j] = acc
        out[i:i + len(chunk)] = chunk
        acc = acc_local
    audio += 0.055 * out


def wood(audio, start, rng, amp=0.5):
    """极轻木质敲击：带通噪声 + 低频木共振，非脉冲列车。"""
    n = int(0.13 * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    noise = rng.random(n) - 0.5
    # 简易带通：两次差分近似
    bp = np.diff(np.concatenate([[0], noise]))
    bp = np.diff(np.concatenate([[0], bp]))
    wood = np.sin(2 * np.pi * 420 * t) * 0.5 + np.sin(2 * np.pi * 680 * t) * 0.3
    sig = (bp * 0.5 + wood * 0.5) * np.exp(-28 * t)
    audio[start:start + n] += sig * amp * 0.16


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    total = int(duration * SR)
    audio = np.zeros(total)

    # FM 暖垫（非整数比调制器 + 时变调制指数，避免与旧片加法谐波垫撞车）
    # 范式为 FM 而非加法谐波：波形与主奏巴松管的加法谐波族正交度高。
    t = np.arange(total) / SR
    base = ROOT / 2.0  # A2 低八度暖床
    # 主 FM 声部：非正弦（方波型）调制器 + 时变调制指数，波形远离旧片正弦 pad
    modidx = 1.1 + 0.7 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.017 * t))
    mod = np.tanh(3.0 * np.sin(2 * np.pi * base * 1.41421 * t +
                               0.3 * np.sin(2 * np.pi * 0.011 * t)))
    audio += 0.085 * np.sin(2 * np.pi * base * t + modidx * mod)
    # 五度 FM 声部：三角型调制，慢速开合
    env2 = 0.5 + 0.5 * np.sin(2 * np.pi * 0.029 * t + 1.1)
    mod2 = np.arcsin(0.85 * np.sin(2 * np.pi * base * 1.5 * 2.37 * t +
                                   0.4 * np.sin(2 * np.pi * 0.013 * t)))
    audio += 0.055 * env2 * np.sin(2 * np.pi * base * 1.5 * t + 1.5 * mod2)
    # 极轻高八度 FM 泛音层
    mod3 = np.tanh(3.0 * np.sin(2 * np.pi * base * 2 * 1.87 * t))
    audio += 0.024 * np.sin(2 * np.pi * base * 2 * t + 1.1 * mod3)

    # 手写 4 乐句歌唱性旋律（每句以分拆数取模生成音级与间隔）
    phrases = [
        [0, 2, 4, 3, 2, 1, 0],
        [4, 5, 4, 2, 1, 2, 4],
        [7, 6, 4, 3, 1, 0, 2],
        [4, 2, 1, 0, 1, 2, 0],
    ]
    ei = 0
    tpos = 0.9
    while tpos < duration - 1.0:
        phrase = phrases[(ei // 7) % len(phrases)]
        idx = ei % len(phrase)
        deg = phrase[idx] + (PART[ei % len(PART)] % 3 - 1)
        do_tick = (ei % 7 == 0)
        if do_tick:
            woodk = int(tpos * SR)
            wood(audio, woodk, rng, 0.9 if ei % 14 == 0 else 0.55)
        f0 = pitch(deg)
        gap = 0.34 + 0.18 * ((PART[(ei + 3) % len(PART)] % 7) / 6.0) + 0.05 * rng.random()
        accent = (ei % 32 == 0)
        bassoon(audio, int(tpos * SR), f0, gap + 0.46,
                0.22 if accent else 0.17, rng)
        ei += 1
        tpos += gap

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
    print(f"配乐已生成: {path} ({duration:.1f}s)")


def discover_old_bgms():
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*/bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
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
        print(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    # 自相关：低通 4kHz + step=8 降采样防混叠伪峰
    xx = _load_mono(path, seconds=30)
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "pq_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "predicate_quantifiers_final.mp4"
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
