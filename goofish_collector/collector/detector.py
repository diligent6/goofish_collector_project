"""DetectorMixin — 反爬降级检测。"""

import time
from playwright.sync_api import Page

from .constants import *


class DetectorMixin:
    """反爬检测相关。"""

    _ANTISCRAP_RENDER_DONE_TEXT = "为你推荐"

    def _is_item_page_degraded(self, page: Page) -> bool:
        body_text = ""
        try:
            body_text = page.locator("body").inner_text(timeout=3000)
        except Exception:
            pass

        try:
            for selector in ITEM_DETAIL_SELECTORS:
                if page.locator(selector).count() > 0:
                    return False
        except Exception:
            pass

        try:
            skeleton_count = page.locator(ANTISCRAP_SKELETON_SELECTOR).count()
            if skeleton_count < ANTISCRAP_SKELETON_MIN_COUNT:
                return False
        except Exception:
            return False

        try:
            if len(body_text.strip()) < 20:
                return False
        except Exception:
            return False

        return True

    def wait_for_item_detail(self, page: Page) -> None:
        deadline = time.time() + self.antiscrap_poll_timeout_s
        wait_selectors = (*ITEM_STATS_SELECTORS, *ITEM_DETAIL_SELECTORS, *ITEM_MAIN_INFO_SELECTORS)
        iteration = 0

        while time.time() < deadline:
            iteration += 1
            for selector in wait_selectors:
                try:
                    if page.locator(selector).count() > 0:
                        return
                except Exception:
                    continue

            if iteration >= 3:
                try:
                    if page.get_by_text(self._ANTISCRAP_RENDER_DONE_TEXT).count() > 0:
                        raise AntiscrapDegradedError("商品详情页触发反爬降级（页面已渲染完毕但无详情数据）")
                except AntiscrapDegradedError:
                    raise
                except Exception:
                    pass

            page.wait_for_timeout(500)

        raise RuntimeError("商品详情主区域未加载")
