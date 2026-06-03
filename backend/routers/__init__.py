"""API routers."""

from .collect import router as collect_router
from .analysis import router as analysis_router
from .item_groups import router as item_groups_router
from .shop_groups import router as shop_groups_router
from .shops import router as shops_router
from .settings import router as settings_router
from .utils import router as utils_router
from .analytics_items import router as analytics_items_router