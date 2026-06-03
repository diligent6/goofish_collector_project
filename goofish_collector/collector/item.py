"""ItemMixin — 商品详情采集、多轮重试、IP 旋转。"""

import time
from typing import Any

from playwright.sync_api import Page

from .constants import *
from proxy.fingerprint import random_context_params, init_fingerprint_hide
from utils import extract_item_id, build_item_key


class ItemMixin:
    """商品详情采集相关方法。"""

    # ---- 商品详情批量采集 ----

    def collect_items(self, item_urls: list[str], shop_referer: str = "", log_prefix: str = "  ") -> list[dict[str, Any]]:
        if not item_urls:
            return []
        total = len(item_urls)
        items: list[dict[str, Any]] = [None] * total
        items_start = time.perf_counter()
        failed_indices = list(range(total))

        for round_num in range(1, 6):
            if not failed_indices:
                break
            if round_num > 1:
                print(f"{log_prefix}第 {round_num} 轮重试: 剩余 {len(failed_indices)} 个失败商品")
            new_failed: list[int] = []
            for pos_in_round, idx in enumerate(failed_indices, start=1):
                item_url = item_urls[idx]
                item_id = extract_item_id(item_url) or item_url
                if self.collect_detail_enabled:
                    round_label = "" if round_num == 1 else f"（第{round_num}轮）"
                    print(f"{log_prefix}[商品 {idx + 1}/{total}]{round_label} 开始采集，剩余 {len(failed_indices) - pos_in_round} 个 | id={item_id}")
                item_start = time.perf_counter()
                item = self.collect_item_with_retry(item_url, shop_referer=shop_referer)
                item_elapsed = time.perf_counter() - item_start
                items[idx] = item
                if self.collect_detail_enabled:
                    self._log_item_result(log_prefix, idx + 1, total, item, item_elapsed)
                if item.get("detailStatus") != "success":
                    new_failed.append(idx)
                sleep_needed = self.detail_interval_ms / 1000
                if round_num > 1:
                    sleep_needed = min(sleep_needed, 0.5)
                if pos_in_round < len(failed_indices) and sleep_needed > 0:
                    time.sleep(sleep_needed)
            if new_failed and len(new_failed) == len(failed_indices) and round_num > 1:
                print(f"{log_prefix}⚠ 第 {round_num} 轮无进展，放弃剩余 {len(new_failed)} 个商品")
                failed_indices = new_failed
                break
            failed_indices = new_failed

        if self.collect_detail_enabled:
            detail_elapsed = time.perf_counter() - items_start
            total_success = sum(1 for item in items if item and item.get("detailStatus") == "success")
            total_failed_count = total - total_success
            if total_failed_count:
                print(f"{log_prefix}商品详情最终: 成功 {total_success}/{total}，失败 {total_failed_count} | 用时 {self._format_duration(detail_elapsed)}")
            else:
                print(f"{log_prefix}商品详情全部采集成功: {total}/{total}，用时 {self._format_duration(detail_elapsed)}")

        for i, item in enumerate(items):
            if item is None:
                item_id = extract_item_id(item_urls[i]) or item_urls[i]
                item_key = build_item_key(item_id) if item_id else item_urls[i]
                items[i] = self._build_failed_item(item_id, item_key, "failed", "被跳过")
        return items

    def _log_item_result(self, log_prefix: str, index: int, total: int, item: dict[str, Any], item_elapsed: float) -> None:
        status = item.get("detailStatus", "unknown")
        elapsed_text = self._format_duration(item_elapsed)
        if status == "success":
            title = self._shorten_text(item.get("title", ""))
            print(f"{log_prefix}[商品 {index}/{total}] 完成: {title} (想要 {item.get('wantCount', 0)} · 浏览 {item.get('viewCount', 0)}) | 本条 {elapsed_text}")
        elif status == "failed":
            error_message = self._shorten_text(item.get("errorMessage", "未知错误"), 48)
            print(f"{log_prefix}[商品 {index}/{total}] 失败: {error_message} | 本条 {elapsed_text}")
        elif status == ANTISCRAP_DEGRADED_STATUS:
            print(f"{log_prefix}[商品 {index}/{total}] ⚠ 反爬降级（当前IP已被风控）| 本条 {elapsed_text}")
        else:
            print(f"{log_prefix}[商品 {index}/{total}] 状态: {status} | 本条 {elapsed_text}")

    def collect_item_with_retry(self, item_url: str, shop_referer: str = "") -> dict[str, Any]:
        item_id = extract_item_id(item_url)
        item_key = build_item_key(item_id) if item_id else item_url
        if self._use_proxy_pool:
            return self._collect_item_with_proxy_rotation(item_url, item_key, item_id, shop_referer)
        last_error = ""
        for _ in range(self.retry_count + 1):
            page = self.context.new_page()
            try:
                return self.collect_item_detail_on_page(page, item_url, shop_referer=shop_referer)
            except AntiscrapDegradedError:
                return self._build_failed_item(item_id, item_key, ANTISCRAP_DEGRADED_STATUS, "反爬降级")
            except Exception as error:
                last_error = str(error)
                time.sleep(1)
            finally:
                page.close()
        return self._build_failed_item(item_id, item_key, "failed", last_error)

    def _close_item_context(self) -> None:
        if self._item_context is not None:
            self._record_proxy_lifespan()
            try:
                self._item_context.close()
            except Exception:
                pass
        self._item_context = None
        self._item_proxy = None
        self._item_page = None
        self._current_proxy_lifespan = 0

    def _collect_item_with_proxy_rotation(self, item_url: str, item_key: str, item_id: str, shop_referer: str) -> dict[str, Any]:
        from proxy.pool import ProxyPoolExhaustedError
        last_error = ""
        tried_proxies: list[str] = []
        for attempt in range(self._proxy_retry_per_item):
            try:
                proxy = self._proxy_pool.acquire()
            except ProxyPoolExhaustedError:
                print(f"  ⚠ 代理池耗尽（已尝试 {tried_proxies}），本条商品标记失败")
                return self._build_failed_item(item_id, item_key, "failed", f"代理池耗尽，已尝试 IP: {tried_proxies}")
            tried_proxies.append(str(proxy))
            if self._item_context is not None and proxy == self._item_proxy:
                item_context = self._item_context
            else:
                self._close_item_context()
                print(f"  [proxy] {proxy}")
                proxy_config = proxy.to_playwright_proxy()
                fp_params = random_context_params()
                item_context = self._browser.new_context(proxy=proxy_config, user_agent=fp_params["user_agent"], viewport=fp_params["viewport"], locale=fp_params["locale"], timezone_id=fp_params["timezone_id"])
                item_context.set_default_timeout(self.page_timeout_ms)
                self._item_context = item_context
                self._item_proxy = proxy
                self._item_page = None
            if self._item_page is None:
                self._item_page = item_context.new_page()
                init_fingerprint_hide(self._item_page)
            page = self._item_page
            try:
                result = self.collect_item_detail_on_page(page, item_url, shop_referer=shop_referer)
                self._proxy_success_count += 1
                self._proxy_total_attempts += 1
                self._current_proxy_lifespan += 1
                return result
            except AntiscrapDegradedError as error:
                self._proxy_lifespan_history.append(self._current_proxy_lifespan)
                self._current_proxy_lifespan = 0
                self._proxy_pool.mark_bad(proxy)
                self._proxy_degraded_count += 1
                self._proxy_total_attempts += 1
                last_error = str(error)
                self._close_item_context()
                msg = f"  ⚠ IP {proxy} 触发反爬降级，已拉黑（第 {attempt + 1}/{self._proxy_retry_per_item} 次尝试）"
                if attempt + 1 < self._proxy_retry_per_item:
                    msg += "，换 IP 重试..."
                print(msg)
                time.sleep(1)
            except Exception as error:
                last_error = str(error)
                self._proxy_lifespan_history.append(self._current_proxy_lifespan)
                self._current_proxy_lifespan = 0
                self._proxy_pool.mark_bad(proxy)
                self._proxy_total_attempts += 1
                self._close_item_context()
                if "Timeout" in str(error) or "timeout" in str(error).lower():
                    self._proxy_timeout_count += 1
                    tag = "超时"
                else:
                    self._proxy_other_error_count += 1
                    tag = "异常"
                print(f"  ⚠ IP {proxy} {tag}: {last_error}，已拉黑（第 {attempt + 1}/{self._proxy_retry_per_item} 次尝试）")
                time.sleep(1)
        return self._build_failed_item(item_id, item_key, "failed", f"换 IP 重试 {self._proxy_retry_per_item} 次均失败，尝试 IP: {tried_proxies}，最后错误: {last_error}")

    def collect_item_detail_on_page(self, page: Page, item_url: str, shop_referer: str = "") -> dict[str, Any]:
        item_id = extract_item_id(item_url)
        item_key = build_item_key(item_id)
        if not self.collect_detail_enabled:
            return {"detailStatus": "skipped", "itemId": item_id, "itemKey": item_key, "itemUrl": item_key, "title": "", "viewCount": 0, "wantCount": 0}
        goto_kwargs: dict[str, Any] = {"wait_until": self.item_wait_until}
        if shop_referer:
            goto_kwargs["referer"] = shop_referer
        page.goto(item_key, **goto_kwargs)
        page.wait_for_timeout(self.item_page_load_ms)
        self.wait_for_item_detail(page)
        detail_locator = self.get_item_detail_locator(page)
        stats_text = self.get_item_stats_text(page)
        title = self.parse_item_title(page, detail_locator)
        view_count = self.parse_view_count(stats_text)
        want_count = self.parse_want_count(stats_text)
        if not title:
            raise RuntimeError(f"商品详情页未解析到标题: {item_key}")
        return {"detailStatus": "success", "itemId": item_id, "itemKey": item_key, "itemUrl": item_key, "title": title, "viewCount": view_count, "wantCount": want_count}

    @staticmethod
    def _build_failed_item(item_id: str, item_key: str, detail_status: str, error_message: str) -> dict[str, Any]:
        return {"detailStatus": detail_status, "itemId": item_id, "itemKey": item_key, "itemUrl": item_key, "title": "", "viewCount": 0, "wantCount": 0, "errorMessage": error_message}
