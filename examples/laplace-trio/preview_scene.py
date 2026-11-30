"""半分辨率预览入口。"""
from laplace_trio_scene import LaplaceTrio as _Base
import laplace_trio_scene as _m

_m.config.pixel_width = 540
_m.config.pixel_height = 676  # 偶数，libx264/yuv420p 要求


class LaplaceTrio(_Base):
    pass
