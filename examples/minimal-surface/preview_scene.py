"""半分辨率预览入口。"""
from minimal_surface_scene import MinimalSurface as _Base
import minimal_surface_scene as _m

_m.config.pixel_width = 540
_m.config.pixel_height = 676  # 偶数，libx264/yuv420p 要求


class MinimalSurface(_Base):
    pass
