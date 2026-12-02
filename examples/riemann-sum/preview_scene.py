"""半分辨率预览入口。"""
from riemann_scene import Riemann as _Base
import riemann_scene as _m

_m.config.pixel_width = 540
_m.config.pixel_height = 676  # 偶数，libx264/yuv420p 要求


class Riemann(_Base):
    pass
