"""半分辨率预览入口。"""
from cauchy_mvt_scene import CauchyMVT as _Base
import cauchy_mvt_scene as _m

_m.config.pixel_width = 540
_m.config.pixel_height = 676  # 偶数，libx264/yuv420p 要求


class CauchyMVT(_Base):
    pass
