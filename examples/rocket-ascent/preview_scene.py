"""半分辨率预览入口。"""
from rocket_scene import Rocket as _Base
import rocket_scene as _m

_m.config.pixel_width = 540
_m.config.pixel_height = 676  # 偶数，libx264/yuv420p 要求


class RocketPreview(_Base):
    pass
