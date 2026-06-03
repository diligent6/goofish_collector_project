"""采集器常量 — DOM 选择器、状态枚举、文案匹配。"""

import re

# DOM 选择器（闲鱼CSS Modules，类名带hash后缀）
ITEM_DETAIL_SELECTORS = (
    '[class^="notLoginContainer--"]',
    '[class^="loginContainer--"]',
    '[class^="item-main-info--"]',
)
ITEM_TITLE_SELECTORS = ('[class^="desc--"]',)
ITEM_STATS_SELECTORS = ('[class^="want--"]',)
ITEM_MAIN_INFO_SELECTORS = ('[class^="item-main-info--"]',)

INVALID_ITEM_TITLES = frozenset({"为你推荐", "闲鱼", "搜索", "", "展开", "包邮", "聊一聊", "立即购买", "收藏", "举报", "担保交易"})
INVALID_SHOP_NAV_TITLES = frozenset({"登录", "订单", "搜索", "消息", "注册", "关注", "宝贝", "信用及评价", "网页版发闲置功能又升级啦！"})
PLACEHOLDER_SHOP_TITLES = frozenset({"我的闲鱼", "闲鱼", ""})

STATS_LINE_PATTERN = re.compile(r"^\d+\s*(?:人想要|浏览|浏览量)$")
UI_NOISE_LINE_PATTERN = re.compile(r"^(¥|￥|\d+\.?\d*$|如服务包含额外费用)")

# 快照/店铺状态枚举
SHOP_READY_STATUS = "ready"
SHOP_EMPTY_STATUS = "empty"
SHOP_PAGE_NOT_READY_STATUS = "page_not_ready"
SHOP_ACCOUNT_BANNED_STATUS = "account_banned"
SHOP_ON_SALE_FILTER_FAILED_STATUS = "on_sale_filter_failed"
ANTISCRAP_DEGRADED_STATUS = "antiscrap_degraded"

# 反爬检测
ANTISCRAP_SKELETON_SELECTOR = ".ant-skeleton"
ANTISCRAP_SKELETON_MIN_COUNT = 10

class AntiscrapDegradedError(RuntimeError):
    """商品详情页触发反爬降级（骨架屏+推荐流兜底，详情数据不可用）。"""

# 店铺封禁检测
SHOP_BANNED_KEYWORDS = ("账号已被处置", "违反法规或闲鱼相关规则", "该用户因违反")

# 店铺昵称选择器
SHOP_NAME_SELECTORS = (
    '[class^="infoTop--"] [class^="nick--"]',
    '[class^="info--"] [class^="nick--"]',
)
