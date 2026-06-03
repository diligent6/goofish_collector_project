"""URL 解析、时间与页面弹窗工具。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Page

BASE_URL = "https://www.goofish.com"

POPUP_REMOVE_SELECTORS = (
    "div.bottomLead--aH0Oblol",
    "div[class*='backdrop']",
    "motion.div[class*='backdrop']",
    "div[class*='bottom-login']",
    "div[class*='dialog-mask']",
    "motion.div[class*='dialog-mask']",
    "div[class*='login-dialog']",
    "div[class*='login-guide']",
    "div[class*='login-mask']",
    "div[class*='login-modal']",
    "div[class*='mask']",
    "motion.div[class*='mask']",
    "div[class*='modal-backdrop']",
    "div[class*='overlay']",
    "div[class*='popup-mask']",
    "div[class^='goofish-login']",
    "motion.div[class^='goofish-login']",
    "div[style*='background-color: rgba(0, 0, 0, 0.5)']",
    "motion.div[style*='background-color: rgba(0, 0, 0, 0.5)']",
    "motion.div[style*='position: fixed'][style*='bottom: 0']",
    "div[style*='position: fixed'][style*='bottom: 0']",
)

POPUP_CLOSE_SELECTORS = (
    '[class*="close--"]',
    '[class*="Close--"]',
    '[class*="closeIcon"]',
    '[aria-label="关闭"]',
    '[aria-label="Close"]',
)

BEIJING_TZ = timezone(timedelta(hours=8))


def beijing_now_iso() -> str:
    """当前北京时间（UTC+8），ISO 毫秒精度，+08:00 结尾。"""
    return datetime.now(BEIJING_TZ).isoformat(timespec="milliseconds")


def utc_now_iso() -> str:
    """兼容旧函数名，实际返回北京时间。"""
    return beijing_now_iso()


def extract_query_param(url: str, param_name: str) -> str:
    values = parse_qs(urlparse(url).query).get(param_name, [])
    return values[0] if values else ""


def extract_user_id(shop_url: str) -> str:
    return extract_query_param(shop_url, "userId")


def extract_item_id(item_url: str) -> str:
    return extract_query_param(item_url, "id")


def build_shop_key(user_id: str) -> str:
    return f"{BASE_URL}/personal?userId={user_id}"


def build_shop_identity(user_id: str) -> str:
    return f"userId:{user_id}"


def build_item_key(item_id: str) -> str:
    return f"{BASE_URL}/item?id={item_id}"


def dismiss_goofish_popups(page: Page) -> bool:
    """
    关闭闲鱼登录/引导弹窗，避免遮挡「在售」等店铺页操作。

    策略：先点关闭按钮，再移除遮罩 DOM，最后恢复 body 滚动。
    """
    dismissed = False

    for selector in POPUP_CLOSE_SELECTORS:
        locator = page.locator(selector).first
        try:
            if locator.count() > 0 and locator.is_visible(timeout=300):
                locator.click(timeout=1000)
                dismissed = True
                page.wait_for_timeout(300)
        except Exception:  # noqa: BLE001
            continue

    clicked_x = page.evaluate(
        """
        () => {
            for (const el of document.querySelectorAll('div, span, i, button, a')) {
                const text = (el.innerText || '').trim();
                if (text !== '×' && text !== '✕' && text !== 'X') continue;
                const rect = el.getBoundingClientRect();
                if (rect.width < 8 || rect.height < 8) continue;
                if (rect.top > window.innerHeight * 0.85) continue;
                el.click();
                return true;
            }
            return false;
        }
        """
    )
    if clicked_x:
        dismissed = True
        page.wait_for_timeout(300)

    removed = page.evaluate(
        """
        (selectors) => {
            let count = 0;
            for (const selector of selectors) {
                document.querySelectorAll(selector).forEach((el) => {
                    el.remove();
                    count += 1;
                });
            }
            document.body.style.overflow = 'auto';
            document.body.style.position = 'static';
            document.body.style.pointerEvents = 'auto';
            document.documentElement.style.overflow = 'auto';
            document.documentElement.style.pointerEvents = 'auto';
            return count > 0;
        }
        """,
        list(POPUP_REMOVE_SELECTORS),
    )
    if removed:
        dismissed = True

    try:
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    except Exception:  # noqa: BLE001
        pass

    return dismissed
