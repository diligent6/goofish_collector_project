"""
代理 IP 池管理器。

在 ProxyProvider 之上封装三个池子：
    - available：未使用过的代理，可分配给新任务
    - used：已使用过的代理，记录了使用次数
    - blacklisted：已拉黑的代理（风控/超时/无数据），永不再用

核心策略（阶段 1 默认）：
    - 每条商品取一个新 IP（max_use_per_ip=1）
    - 失效 IP 自动移入黑名单
    - 池耗尽时抛出 ProxyPoolExhaustedError

后续阶段可调大 max_use_per_ip 以降低 IP 消耗。
"""

from __future__ import annotations

from threading import Lock
from typing import Any

from .provider import Proxy, ProxyProvider


class ProxyPoolExhaustedError(RuntimeError):
    """代理池已耗尽，无可用 IP。"""


class ProxyPool:
    """
    IP 池管理器。

    Args:
        provider: 代理 IP 提供者（如 StaticProxyProvider）。
        max_use_per_ip: 单个 IP 最多使用次数（默认 1，阶段 1 策略）。
    """

    def __init__(self, provider: ProxyProvider, max_use_per_ip: int = 1):
        self._provider = provider
        self._max_use_per_ip = max_use_per_ip
        self._lock = Lock()

        # {Proxy: use_count}
        self._used: dict[Proxy, int] = {}
        # 黑名单
        self._blacklisted: set[Proxy] = set()

    # ---- 对外接口 ----

    def acquire(self) -> Proxy:
        """
        获取一个可用代理。

        优先级：
            1. 从已用池中找未达上限的
            2. 从 provider 获取新代理

        Raises:
            ProxyPoolExhaustedError: 无可用代理。
        """
        with self._lock:
            # 优先复用未达上限的已用 IP
            for proxy, count in self._used.items():
                if count < self._max_use_per_ip and proxy not in self._blacklisted:
                    self._used[proxy] = count + 1
                    return proxy

            # 从 provider 获取新 IP
            proxy = self._provider.get_proxy()
            if proxy is None:
                raise ProxyPoolExhaustedError("代理池已耗尽，无可用 IP")

            if proxy in self._blacklisted:
                # provider 返回了已拉黑的 IP（如静态列表场景），跳过
                raise ProxyPoolExhaustedError(
                    f"Provider 返回的代理已在黑名单: {proxy}"
                )

            self._used[proxy] = 1
            self._provider.mark_used(proxy)
            return proxy

    def mark_bad(self, proxy: Proxy) -> None:
        """
        标记代理失效（风控/超时/无数据），移入黑名单。

        同时通知底层 provider（如果支持）。
        """
        with self._lock:
            self._blacklisted.add(proxy)
            self._used.pop(proxy, None)

        self._provider.mark_bad(proxy)

    def release(self, proxy: Proxy) -> None:
        """
        释放代理回池（使用次数 -1）。
        当次数归零时移回可用状态。
        """
        with self._lock:
            if proxy in self._used:
                self._used[proxy] = max(0, self._used[proxy] - 1)
                if self._used[proxy] == 0:
                    del self._used[proxy]

    @property
    def stats(self) -> dict[str, Any]:
        """池状态快照（供日志/监控）。"""
        with self._lock:
            return {
                "available_from_provider": max(0, self._provider.remaining()),
                "used": len(self._used),
                "blacklisted": len(self._blacklisted),
                "total_acquired": sum(self._used.values()),
                "max_use_per_ip": self._max_use_per_ip,
            }

    def has_available(self) -> bool:
        """是否还有可用代理。"""
        with self._lock:
            # 已用池有未达上限的
            for proxy, count in self._used.items():
                if count < self._max_use_per_ip and proxy not in self._blacklisted:
                    return True
            # provider 还有剩余
            return self._provider.remaining() != 0

    def reset(self) -> None:
        """清空所有状态（测试用）。"""
        with self._lock:
            self._used.clear()
            self._blacklisted.clear()
