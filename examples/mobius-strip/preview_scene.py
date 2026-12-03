"""半分辨率预览入口。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mobius_scene import MobiusStrip as _Base
import mobius_scene as _m

_m.config.pixel_width = 540
_m.config.pixel_height = 676  # 偶数，libx264/yuv420p 要求


class MobiusStrip(_Base):
    pass
