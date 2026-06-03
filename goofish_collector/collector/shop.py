"""ShopMixin — 店铺页访问、链接提取、在售筛选。"""

import re
import time
from typing import Any

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .constants import *


class ShopMixin:
    """店铺页相关方法。依赖 self.config / self.context 等属性。"""

    # ---- JSON 结构组装 ----

    def _build_shop_snapshot(self, captured_at: str, items: list[dict[str, Any]], scan_status: str, status_message: str = "", on_sale_count: int = 0) -> dict[str, Any]:
        snapshot = {"capturedAt": captured_at, "detailInterval": self.detail_interval_ms / 1000, "items": items, "scanLimit": str(self.scan_limit), "scanStatus": scan_status, "snapshotId": captured_at, "onSaleCount": on_sale_count}
        if status_message:
            snapshot["statusMessage"] = status_message
        return snapshot

    def _build_shop_data(self, shop_url: str, user_id: str, captured_at: str, shop_name: str, snapshot: dict[str, Any]) -> dict[str, Any]:
        return {"shopKey": _build_shop_key_ref(user_id), "shopIdentity": _build_shop_identity_ref(user_id), "shopUrl": shop_url, "shopName": shop_name, "createdAt": captured_at, "updatedAt": captured_at, "lastBackupAt": "", "lastBackupReminderAt": "", "snapshots": [snapshot]}

    # ---- 店名解析 ----

    def _is_valid_shop_name(self, name: str) -> bool:
        name = name.strip()
        return bool(name and len(name) >= 2 and name not in PLACEHOLDER_SHOP_TITLES and name not in INVALID_SHOP_NAV_TITLES)

    def _read_shop_name_from_page(self, page: Page) -> str:
        for selector in SHOP_NAME_SELECTORS:
            locator = page.locator(selector).first
            try:
                if locator.count() > 0:
                    name = locator.inner_text(timeout=1000).strip()
                    if self._is_valid_shop_name(name):
                        return name
            except Exception:
                continue
        page_title = page.title().strip()
        page_title = re.sub(r"[-_｜|_].*$", "", page_title).strip()
        if self._is_valid_shop_name(page_title):
            return page_title
        nick_locators = page.locator('[class^="nick--"]')
        try:
            nick_count = nick_locators.count()
        except Exception:
            nick_count = 0
        for index in range(nick_count):
            try:
                name = nick_locators.nth(index).inner_text(timeout=500).strip()
                if self._is_valid_shop_name(name):
                    return name
            except Exception:
                continue
        return ""

    def parse_shop_name(self, page: Page) -> str:
        return self._read_shop_name_from_page(page)

    def collect_item_urls(self, page: Page) -> list[str]:
        item_urls: list[str] = []
        no_new_item_rounds = 0
        while True:
            current_urls = self.extract_item_urls_from_page(page)
            old_count = len(item_urls)
            for item_url in current_urls:
                if item_url not in item_urls:
                    item_urls.append(item_url)
            if self.scan_limit > 0 and len(item_urls) >= self.scan_limit:
                item_urls = item_urls[:self.scan_limit]
                print(f"  → 已达 scan_limit={self.scan_limit}，停止继续滚动")
                break
            if len(item_urls) == old_count:
                no_new_item_rounds += 1
            else:
                no_new_item_rounds = 0
            if no_new_item_rounds >= self.max_no_new_item_rounds:
                break
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(self.scroll_pause_ms)
        return item_urls

    def extract_item_urls_from_page(self, page: Page) -> list[str]:
        from utils import extract_item_id, build_item_key
        urls = page.eval_on_selector_all("a[href]", """elements => elements.map(a => a.href).filter(href => href && href.includes('/item') && href.includes('id='))""")
        normalized: list[str] = []
        for url in urls:
            item_id = extract_item_id(url)
            if item_id:
                normalized.append(build_item_key(item_id))
        return list(dict.fromkeys(normalized))

    # ---- 在售数读取 ----

    def _read_on_sale_count(self, page: Page) -> int:
        """从页面上提取在售商品数量（闲鱼店铺 tab 中的「在售 N」）。

        使用多层策略，逐一尝试直到成功。
        """
        # 策略1: 找所有 tabItem 类元素，提取"在售"后的数字
        count = page.evaluate("""() => {
            // 匹配各种 CSS module class 命名: tabItem, TabItem, tab-item, tab_indicator 等
            const items = document.querySelectorAll('[class*="tabItem"], [class*="TabItem"], [class*="tab-item"]');
            for (const el of items) {
                const text = (el.innerText || '').trim();
                // 格式: "在售" 或 "在售2908" 或 "在售 2908"
                const m = text.match(/^在售\\s*(\\d+)$/);
                if (m) return parseInt(m[1], 10);
            }
            return null;
        }""")
        if count is not None and count > 0:
            return count

        # 策略2: 找所有包含"在售"文本且有数字的元素
        count = page.evaluate("""() => {
            for (const el of document.querySelectorAll('div, span, button, a')) {
                const text = (el.innerText || '').trim();
                if (!text.includes('在售')) continue;
                const m = text.match(/在售\\s*(\\d+)/);
                if (m) return parseInt(m[1], 10);
            }
            return null;
        }""")
        if count is not None and count > 0:
            return count

        # 策略3: 用 Playwright 内置文本定位器
        for attempt in range(5):
            try:
                locator = page.get_by_text(re.compile(r"在售\s*\d+"))
                text = locator.first.inner_text(timeout=1500)
                m = re.search(r"在售\s*(\d+)", text)
                if m:
                    v = int(m.group(1))
                    if v > 0:
                        return v
            except Exception:
                pass
            page.wait_for_timeout(1000)

        print("  ⚠ 未能提取到在售数（页面可能未渲染或 DOM 结构变化）")
        return 0

    # ---- 在售筛选 ----

    def select_on_sale_filter(self, page: Page) -> bool:
        from utils import dismiss_goofish_popups
        if not self.shop_filter_on_sale:
            return True
        for attempt in range(1, 4):
            dismiss_goofish_popups(page)
            page.wait_for_timeout(400)
            if self._click_on_sale_tab(page):
                page.wait_for_timeout(self.shop_filter_click_wait_ms)
                if self._is_on_sale_filter_active(page):
                    return True
            if attempt < 3:
                print(f"提示: 第 {attempt} 次切换「在售」未成功，关闭弹窗后重试...")
                page.wait_for_timeout(500)
        return False

    def _click_on_sale_tab(self, page: Page) -> bool:
        clicked = page.evaluate("""() => { const pattern = /^在售(?:\\s+\\d+)?$/; let scope = null; for (const el of document.querySelectorAll('motion.div, div')) { const text = (el.innerText || '').replace(/\\s+/g, ' ').trim(); if (text.includes('在售') && text.includes('全部') && text.length < 80) { scope = el; break; } } const nodes = scope ? scope.querySelectorAll('motion.div, div, span, button, a, p') : document.querySelectorAll('motion.div, div, span, button, a, p'); const candidates = []; for (const el of nodes) { const text = (el.innerText || '').trim(); if (!pattern.test(text)) continue; const rect = el.getBoundingClientRect(); if (rect.width < 1 || rect.height < 1) continue; if (rect.top < 0 || rect.top > window.innerHeight) continue; candidates.push({ el, area: rect.width * rect.height }); } if (!candidates.length) return false; candidates.sort((a, b) => a.area - b.area); candidates[0].el.click(); return true; }""")
        if clicked:
            return True
        try:
            page.get_by_text(re.compile(r"^在售\s*\d*$")).first.click(timeout=3000)
            return True
        except Exception:
            return False

    def _is_on_sale_filter_active(self, page: Page) -> bool:
        return bool(page.evaluate("""() => { const pattern = /^在售(?:\\s+\\d+)?$/; for (const el of document.querySelectorAll('motion.div, div, span, button, a')) { const text = (el.innerText || '').trim(); if (!pattern.test(text)) continue; let node = el; for (let depth = 0; depth < 6 && node; depth++) { const cls = String(node.className || ''); if (/active|selected|current|Active|Selected|Current|checked/.test(cls)) return true; node = node.parentElement; } } const bodyText = document.body.innerText || ''; return bodyText.includes('在售') && !bodyText.includes('短信登录'); }"""))

    # ---- 店铺页状态检测 ----

    def _is_shop_account_banned(self, page: Page) -> bool:
        try:
            body_text = page.locator("body").inner_text(timeout=3000)
        except Exception:
            return False
        return any(keyword in body_text for keyword in SHOP_BANNED_KEYWORDS)

    def _read_shop_banned_message(self, page: Page) -> str:
        try:
            body_text = page.locator("body").inner_text(timeout=3000)
        except Exception:
            return ""
        for line in body_text.splitlines():
            line = line.strip()
            if any(keyword in line for keyword in SHOP_BANNED_KEYWORDS):
                return line
        return "该用户因违反法规或闲鱼相关规则账号已被处置"

    def _build_shop_not_ready_message(self, page: Page) -> str:
        try:
            current_url = page.url
        except Exception:
            current_url = ""
        try:
            title = page.title().strip()
        except Exception:
            title = ""
        try:
            body_text = page.locator("body").inner_text(timeout=2000)
        except Exception:
            body_text = ""

        lower_text = f"{current_url}\n{title}\n{body_text}".lower()
        hints: list[str] = []
        for marker, hint in (
            ("login", "login"),
            ("passport", "login"),
            ("captcha", "captcha"),
            ("verify", "verify"),
            ("security", "security"),
            ("error", "error"),
            ("sorry", "error"),
        ):
            if marker in lower_text and hint not in hints:
                hints.append(hint)

        body_sample = " ".join(body_text.split())[:160]
        parts = [
            f"url={current_url or '-'}",
            f"title={title or '-'}",
            f"body_len={len(body_text)}",
        ]
        if hints:
            parts.append("hints=" + ",".join(hints))
        if body_sample:
            parts.append(f"body_sample={body_sample}")
        return "page not ready; " + "; ".join(parts)

    def _is_shop_page_rendered(self, page: Page) -> bool:
        if self._read_shop_name_from_page(page):
            return True
        try:
            body_text = page.locator("body").inner_text(timeout=2000)
        except Exception:
            return False
        return "宝贝" in body_text and ("在售" in body_text or "全部" in body_text)

    def wait_for_shop_ready(self, page: Page, user_id: str) -> str:
        deadline = time.time() + self.shop_ready_timeout_ms / 1000
        detected_shop_name = ""
        while time.time() < deadline:
            if self._is_shop_account_banned(page):
                return SHOP_ACCOUNT_BANNED_STATUS
            shop_name = self._read_shop_name_from_page(page)
            if shop_name:
                detected_shop_name = shop_name
            if self._is_shop_page_rendered(page):
                return SHOP_READY_STATUS
            page.wait_for_timeout(self.shop_ready_poll_ms)
        if self._is_shop_account_banned(page):
            return SHOP_ACCOUNT_BANNED_STATUS
        if detected_shop_name or self._is_shop_page_rendered(page):
            return SHOP_READY_STATUS
        return SHOP_PAGE_NOT_READY_STATUS


def _build_shop_key_ref(user_id: str) -> str:
    from utils import build_shop_key
    return build_shop_key(user_id)


def _build_shop_identity_ref(user_id: str) -> str:
    from utils import build_shop_identity
    return build_shop_identity(user_id)
