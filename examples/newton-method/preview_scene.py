"""半分辨率预览入口。"""
from newton_scene import Newton as _Base
import newton_scene as _m

_m.config.pixel_width = 540
_m.config.pixel_height = 676  # 偶数，libx264/yuv420p 要求


class Newton(_Base):
    pass
