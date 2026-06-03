"""
GoofishCollector — 闲鱼店铺商品采集器（主类）。

由 shop/item/detector/parser 四个 mixin 组合而成。
"""

from __future__ import annotations

import time
from typing import Any

from playwright.sync_api import BrowserContext, Page

from utils import extract_item_id, extract_user_id, beijing_now_iso, build_item_key, build_shop_key, build_shop_identity

from .constants import *
from .shop import ShopMixin
from proxy.fingerprint import random_context_params, init_fingerprint_hide
from .item import ItemMixin
from .detector import DetectorMixin
from .parser import ParserMixin


class GoofishCollector(ShopMixin, ItemMixin, DetectorMixin, ParserMixin):
    """闲鱼店铺采集器。"""

    def __init__(
        self,
        context: BrowserContext,
        config: dict[str, Any],
        browser: Any | None = None,
        proxy_pool: Any | None = None,
        page_timeout_ms: int = 10000,
    ):
        self.context = context
        self.config = config
        self._browser = browser
        self._proxy_pool = proxy_pool
        self.page_timeout_ms = page_timeout_ms
        self._proxy_retry_per_item = 3
        self._item_context = None
        self._item_proxy = None
        self._item_page = None
        self._current_proxy_lifespan = 0
        self._proxy_lifespan_history: list[int] = []
        self._proxy_total_attempts = 0
        self._proxy_success_count = 0
        self._proxy_timeout_count = 0
        self._proxy_degraded_count = 0
        self._proxy_other_error_count = 0
        self.scan_limit = int(config.get("scan_limit", 0))
        self.detail_interval_ms = int(config.get("detail_interval_ms", 1500))
        self.item_page_load_ms = int(config.get("item_page_load_ms", 2500))
        self.item_wait_until = str(config.get("item_wait_until", "domcontentloaded"))
        self.scroll_pause_ms = int(config.get("scroll_pause_ms", 300))
        self.max_no_new_item_rounds = int(config.get("max_no_new_item_rounds", 5))
        self.retry_count = int(config.get("retry_count", 2))
        self.collect_detail_enabled = bool(config.get("collect_detail", True))
        self.shop_wait_until = str(config.get("shop_wait_until", "domcontentloaded"))
        self.shop_page_load_ms = int(config.get("shop_page_load_ms", 2500))
        self.shop_ready_timeout_ms = int(config.get("shop_ready_timeout_ms", 30000))
        self.shop_ready_poll_ms = int(config.get("shop_ready_poll_ms", 500))
        self.shop_retry_count = int(config.get("shop_retry_count", 2))
        self.shop_goto_timeout_ms = int(config.get("shop_goto_timeout_ms", 0))
        self.shop_filter_on_sale = bool(config.get("shop_filter_on_sale", True))
        self.shop_filter_click_wait_ms = int(config.get("shop_filter_click_wait_ms", 1000))
        self.antiscrap_poll_timeout_s = int(config.get("antiscrap_poll_timeout_s", 10))

    @property
    def _use_proxy_pool(self) -> bool:
        return self._browser is not None and self._proxy_pool is not None

    # ---- 店铺采集主流程 ----

    def collect_shop(self, shop_url: str, shop_index: int | None = None, shop_total: int | None = None, urls_only: bool = False, scan_limit: int | None = None) -> dict[str, Any]:
        if scan_limit is not None:
            self.scan_limit = scan_limit
        shop_start = time.perf_counter()
        captured_at = beijing_now_iso()
        user_id = extract_user_id(shop_url)
        log_prefix = self._build_shop_log_prefix(shop_index, shop_total, user_id)
        if not user_id:
            raise ValueError(f"无法从店铺链接中提取 userId: {shop_url}")
        page = self.context.new_page()
        proxy_ctx = None
        try:
            # ===== 店铺页加载重试：第1次主IP，失败后换代理IP =====
            loaded = False
            try:
                goto_kwargs = {"wait_until": self.shop_wait_until}
                if self.shop_goto_timeout_ms > 0:
                    goto_kwargs["timeout"] = self.shop_goto_timeout_ms
                page.goto(shop_url, **goto_kwargs)
                loaded = True
            except Exception as e:
                print(f"{log_prefix}店铺页加载超时（主IP）: {type(e).__name__}")

            if not loaded and self._use_proxy_pool and self.shop_retry_count > 0:
                page.close()
                page = None
                print(f"{log_prefix}切换代理IP重试...")
                for retry_idx in range(self.shop_retry_count):
                    temp_ctx = None
                    temp_page = None
                    proxy = None
                    try:
                        from proxy.pool import ProxyPoolExhaustedError
                        proxy = self._proxy_pool.acquire()
                        print(f"{log_prefix}[店铺代理] {proxy}")
                        temp_ctx = self._browser.new_context(
                            proxy=proxy.to_playwright_proxy(),
                            **random_context_params(),
                        )
                        if self.page_timeout_ms:
                            temp_ctx.set_default_timeout(self.page_timeout_ms)
                        temp_page = temp_ctx.new_page()
                        init_fingerprint_hide(temp_page)
                        goto_kwargs = {"wait_until": self.shop_wait_until}
                        if self.shop_goto_timeout_ms > 0:
                            goto_kwargs["timeout"] = self.shop_goto_timeout_ms
                        temp_page.goto(shop_url, **goto_kwargs)
                        # 成功，用此 page 和 ctx 继续后续流程
                        page = temp_page
                        proxy_ctx = temp_ctx
                        temp_page = None
                        temp_ctx = None
                        loaded = True
                        break
                    except ProxyPoolExhaustedError:
                        print(f"{log_prefix}代理池已耗尽，放弃重试")
                        break
                    except Exception as pe:
                        print(f"{log_prefix}代理重试{retry_idx+1}/{self.shop_retry_count}次失败: {type(pe).__name__}")
                        if proxy:
                            self._proxy_pool.mark_bad(proxy)
                        if temp_page:
                            try: temp_page.close()
                            except: pass
                        if temp_ctx:
                            try: temp_ctx.close()
                            except: pass
                        if retry_idx < self.shop_retry_count - 1:
                            time.sleep(1)

            if not loaded:
                err_msg = (f"主IP+{self.shop_retry_count}次代理重试均失败"
                          if self._use_proxy_pool and self.shop_retry_count > 0
                          else "店铺页无法加载")
                print(f"{log_prefix}提示: {err_msg}，标记{SHOP_PAGE_NOT_READY_STATUS}")
                sd = self._build_shop_data(shop_url, user_id, captured_at, "",
                    self._build_shop_snapshot(captured_at, [], SHOP_PAGE_NOT_READY_STATUS, err_msg))
                self._log_shop_finished(log_prefix, sd, shop_start, 0)
                return sd

            # ===== 原有逻辑（一字不改） =====
            page.wait_for_timeout(self.shop_page_load_ms)
            ready_status = self.wait_for_shop_ready(page, user_id)
            if ready_status == SHOP_ACCOUNT_BANNED_STATUS:
                banned_message = self._read_shop_banned_message(page)
                print(f"{log_prefix}提示: 店铺账号已被处置，已标记快照 {SHOP_ACCOUNT_BANNED_STATUS}")
                sd = self._build_shop_data(shop_url, user_id, captured_at, "", self._build_shop_snapshot(captured_at, [], SHOP_ACCOUNT_BANNED_STATUS, banned_message))
                self._log_shop_finished(log_prefix, sd, shop_start, 0)
                return sd
            if ready_status == SHOP_PAGE_NOT_READY_STATUS:
                print(f"{log_prefix}提示: 店铺页未加载完成，已标记 {SHOP_PAGE_NOT_READY_STATUS}")
                sd = self._build_shop_data(shop_url, user_id, captured_at, "", self._build_shop_snapshot(captured_at, [], SHOP_PAGE_NOT_READY_STATUS))
                self._log_shop_finished(log_prefix, sd, shop_start, 0)
                return sd
            shop_name = self.parse_shop_name(page)
            shop_label = shop_name or f"userId={user_id}"
            print(f"{log_prefix}店铺页就绪: {shop_label}")
            if self.shop_filter_on_sale and not self.select_on_sale_filter(page):
                print(f"{log_prefix}提示: 未能切换到「在售」筛选")
                sd = self._build_shop_data(shop_url, user_id, captured_at, shop_name, self._build_shop_snapshot(captured_at, [], SHOP_ON_SALE_FILTER_FAILED_STATUS, "未能切换到在售"))
                self._log_shop_finished(log_prefix, sd, shop_start, 0)
                return sd
            # 给页面时间确保 React 渲染完 tab
            page.wait_for_timeout(2000)
            # 打印页面片段用于调试
            debug_tabs = page.evaluate("""() => {
                const items = document.querySelectorAll('[class*="tabItem"], [class*="TabItem"]');
                return Array.from(items).map(el => el.innerText.trim());
            }""")
            print(f"{log_prefix}DEBUG tabs文本: {debug_tabs}")
            on_sale_count = self._read_on_sale_count(page)
            print(f"{log_prefix}在售商品数: {on_sale_count}")
            print(f"{log_prefix}正在滚动店铺列表，提取商品链接...")
            item_urls = self.collect_item_urls(page)
            print(f"{log_prefix}链接提取完成，共 {len(item_urls)} 个商品")
            if urls_only:
                print(f"{log_prefix}仅提取链接模式，跳过商品详情采集")
                sd = self._build_shop_data(shop_url, user_id, captured_at, shop_name, self._build_shop_snapshot(captured_at, [], SHOP_EMPTY_STATUS, "仅提取链接，未采集详情", on_sale_count=on_sale_count))
                sd["_urls_only_items"] = [{"itemId": extract_item_id(url), "itemUrl": url} for url in item_urls]
                sd["_urls_only"] = True
                print(f"{log_prefix}链接提取完成: {len(item_urls)} 个商品")
                return sd
            if not item_urls:
                print(f"{log_prefix}无商品链接，跳过详情采集")
            elif not self.collect_detail_enabled:
                print(f"{log_prefix}已关闭详情采集（collect_detail=false），仅保留链接")
            items = self.collect_items(item_urls, shop_referer=shop_url, log_prefix=log_prefix)
            scan_status = "completed" if item_urls else SHOP_EMPTY_STATUS
            snapshot = self._build_shop_snapshot(captured_at, items, scan_status, on_sale_count=on_sale_count)
            sd = self._build_shop_data(shop_url, user_id, captured_at, shop_name, snapshot)
            self._log_shop_finished(log_prefix, sd, shop_start, len(item_urls))
            return sd
        finally:
            if proxy_ctx:
                proxy_ctx.close()
            elif page:
                page.close()

    # ---- 日志辅助 ----

    @staticmethod
    def _format_duration(seconds: float) -> str:
        if seconds < 60:
            return f"{seconds:.1f}秒"
        minutes = int(seconds // 60)
        secs = seconds % 60
        if minutes < 60:
            return f"{minutes}分{secs:.0f}秒"
        hours = minutes // 60
        minutes = minutes % 60
        return f"{hours}小时{minutes}分{secs:.0f}秒"

    @staticmethod
    def _format_avg_per_item(total_seconds: float, item_count: int) -> str:
        if item_count <= 0:
            return ""
        return GoofishCollector._format_duration(total_seconds / item_count)

    def _record_proxy_lifespan(self) -> None:
        if self._current_proxy_lifespan > 0:
            self._proxy_lifespan_history.append(self._current_proxy_lifespan)
        self._current_proxy_lifespan = 0

    def get_proxy_quality_report(self) -> str:
        self._record_proxy_lifespan()
        total = self._proxy_total_attempts
        if total == 0:
            return ""
        bad = self._proxy_timeout_count + self._proxy_degraded_count + self._proxy_other_error_count
        bad_rate = bad / total * 100
        if bad_rate <= 10:
            grade, advice = "🟢 优秀", ""
        elif bad_rate <= 25:
            grade, advice = "🟡 一般", "IP 可用率尚可，部分 IP 质量偏低"
        elif bad_rate <= 40:
            grade, advice = "🟠 偏差", "IP 损耗较高，超时或反爬占比较多"
        else:
            grade, advice = "🔴 很差", "IP 损耗严重，大部分 IP 不可用"
        lifespan_history = [c for c in self._proxy_lifespan_history if c > 0]
        total_ips = len(lifespan_history)
        avg_lifespan = f"{sum(lifespan_history) / total_ips:.1f}" if lifespan_history else "N/A"
        lines = [f"  📊 IP 质量报告: {grade}", f"  总尝试 {total} 次 | 成功 {self._proxy_success_count} | 拉黑 {bad}（超时 {self._proxy_timeout_count} · 反爬 {self._proxy_degraded_count} · 其他 {self._proxy_other_error_count}）", f"  拉黑率 {bad_rate:.1f}%（超时率 {self._proxy_timeout_count / total * 100:.1f}% · 反爬率 {self._proxy_degraded_count / total * 100:.1f}%）", f"  消耗 IP {total_ips} 个 | 平均每个存活 {avg_lifespan} 条商品"]
        if advice:
            lines.append(f"  💡 {advice}")
        return "\n".join(lines)

    @staticmethod
    def _build_shop_log_prefix(shop_index: int | None, shop_total: int | None, user_id: str) -> str:
        if shop_index is not None and shop_total is not None:
            return f"  [{shop_index}/{shop_total} userId={user_id}] "
        return f"  [userId={user_id}] "

    def _log_shop_finished(self, log_prefix: str, shop_data: dict[str, Any], shop_start: float, item_total: int) -> None:
        snapshot = shop_data["snapshots"][-1]
        items = snapshot.get("items", [])
        success_count = sum(1 for item in items if item.get("detailStatus") == "success")
        failed_count = sum(1 for item in items if item.get("detailStatus") in {"failed", "skipped"})
        degraded_count = sum(1 for item in items if item.get("detailStatus") == ANTISCRAP_DEGRADED_STATUS)
        elapsed = time.perf_counter() - shop_start
        shop_label = shop_data.get("shopName") or shop_data.get("shopIdentity", "")
        scan_status = snapshot.get("scanStatus", "unknown")
        elapsed_text = self._format_duration(elapsed)
        avg_text = f"，平均 {self._format_avg_per_item(elapsed, item_total)}/商品" if item_total > 0 else ""
        if item_total > 0 and self.collect_detail_enabled:
            parts = [f"商品 {success_count}/{item_total} 成功"]
            if failed_count:
                parts.append(f"失败 {failed_count}")
            if degraded_count:
                parts.append(f"⚠ 反爬降级 {degraded_count}")
            print(f"{log_prefix}本店采集结束: {shop_label} | " + "，".join(parts) + f" | scanStatus={scan_status} | 用时 {elapsed_text}{avg_text}")
        else:
            print(f"{log_prefix}本店采集结束: {shop_label} | scanStatus={scan_status} | 用时 {elapsed_text}{avg_text}")

    @staticmethod
    def _shorten_text(text: str, max_len: int = 36) -> str:
        text = text.replace("\n", " ").strip()
        if len(text) <= max_len:
            return text
        return text[:max_len - 1] + "…"
