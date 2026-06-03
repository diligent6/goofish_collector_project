"""ParserMixin — 商品标题、浏览量、想要数解析。"""

import re
from playwright.sync_api import Page

from .constants import *


class ParserMixin:
    """详情页 DOM 解析。"""

    def get_item_detail_locator(self, page: Page):
        for selector in ITEM_DETAIL_SELECTORS:
            locator = page.locator(selector).first
            if locator.count() > 0:
                return locator
        return page.locator("body")

    def get_item_stats_text(self, page: Page) -> str:
        for selector in ITEM_STATS_SELECTORS:
            locator = page.locator(selector).first
            if locator.count() > 0:
                return locator.inner_text(timeout=3000)
        for selector in ITEM_MAIN_INFO_SELECTORS:
            locator = page.locator(selector).first
            if locator.count() > 0:
                return locator.inner_text(timeout=3000)
        body_text = page.locator("body").inner_text(timeout=5000)
        return body_text.split("为你推荐")[0]

    def parse_item_title(self, page: Page, detail_locator=None) -> str:
        if detail_locator is None:
            detail_locator = self.get_item_detail_locator(page)
        title = self._parse_title_from_desc_dom(detail_locator)
        if title:
            return title
        for selector in ITEM_TITLE_SELECTORS:
            title_locator = detail_locator.locator(selector).first
            try:
                if title_locator.count() > 0:
                    text = title_locator.inner_text(timeout=2000).strip()
                    title = self._pick_title_line(text)
                    if title:
                        return title
            except Exception:
                continue
        detail_text = detail_locator.inner_text(timeout=3000)
        title = self._parse_title_from_detail_text(detail_text)
        if title:
            return title
        return self._parse_title_from_page_title(page)

    def _is_invalid_title_line(self, line: str) -> bool:
        line = line.strip()
        if not line or line in INVALID_ITEM_TITLES:
            return True
        if STATS_LINE_PATTERN.match(line):
            return True
        if UI_NOISE_LINE_PATTERN.match(line):
            return True
        if "¥" in line or "￥" in line:
            return True
        if re.fullmatch(r"\d+\.?\d*", line):
            return True
        return False

    def _pick_title_line(self, text: str) -> str:
        for line in text.splitlines():
            line = line.strip()
            if not self._is_invalid_title_line(line):
                return line
        return ""

    def _parse_title_from_desc_dom(self, detail_locator) -> str:
        desc_locator = detail_locator.locator(ITEM_TITLE_SELECTORS[0]).first
        if desc_locator.count() == 0:
            return ""
        try:
            title = desc_locator.evaluate("""(element) => { const isValid = (text) => { if (!text) return false; if (/^\\d+\\s*(?:人想要|浏览|浏览量)$/.test(text)) return false; if (text.includes('¥') || text.includes('￥')) return false; if (text.length < 4) return false; return true; }; const nodes = element.querySelectorAll('span span, span, div'); for (const node of nodes) { const text = (node.innerText || '').trim().split('\\n')[0].trim(); if (isValid(text)) return text; } for (const line of (element.innerText || '').split('\\n')) { const text = line.trim(); if (isValid(text)) return text; } return ''; }""")
            title = str(title).strip()
            if title and not self._is_invalid_title_line(title):
                return title
        except Exception:
            pass
        return ""

    def _parse_title_from_detail_text(self, text: str) -> str:
        lines = [line.strip() for line in text.splitlines()]
        for index, line in enumerate(lines):
            if STATS_LINE_PATTERN.match(line):
                for next_line in lines[index + 1:]:
                    if not self._is_invalid_title_line(next_line):
                        return next_line
        return self._pick_title_line(text)

    def _parse_title_from_page_title(self, page: Page) -> str:
        page_title = page.title().strip()
        if not page_title:
            return ""
        title = re.sub(r"[-_｜|].*$", "", page_title).strip()
        if self._is_invalid_title_line(title):
            return ""
        return title

    def parse_view_count(self, text: str) -> int:
        match = re.search(r"(\d+)浏览", text)
        return int(match.group(1)) if match else 0

    def parse_want_count(self, text: str) -> int:
        match = re.search(r"(\d+)人想要", text)
        return int(match.group(1)) if match else 0
