"""
共享模块 - 提供采集器和后端共享的数据库访问层。
"""

from .database import (
    DATABASE_PATH,
    init_db,
    get_db,
    ShopDB,
    ItemDB,
    SnapshotDB,
    ItemRecordDB,
    ShopGroupDB,
    ShopGroupAssignDB,
)