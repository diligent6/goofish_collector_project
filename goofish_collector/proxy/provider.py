"""
代理 IP 提供者抽象层。

设计思路：
    - 定义 Proxy 数据类和 ProxyProvider 抽象基类
    - 内置 StaticProxyProvider（从静态列表轮询，适合小规模测试）
    - 后续可扩展：KuaidailiProvider、QingguoProvider 等，只需实现 get_proxy()

Playwright 代理格式：
    {"server": "http://host:port", "username": "...", "password": "..."}

使用示例：
    provider = StaticProxyProvider(["http://1.2.3.4:8080", "http://5.6.7.8:8080"])
    proxy = provider.get_proxy()  # → {"server": "http://1.2.3.4:8080"}
    provider.mark_bad(proxy)      # → 拉黑
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from threading import Lock
from typing import Any


@dataclass
class Proxy:
    """单个代理 IP 配置，可直接解包传给 Playwright new_context(proxy=...)。"""

    server: str  # "http://host:port" 或 "socks5://host:port"
    username: str | None = None
    password: str | None = None

    def to_playwright_proxy(self) -> dict[str, str]:
        """转为 Playwright browser.new_context(proxy={...}) 格式。"""
        config: dict[str, str] = {"server": self.server}
        if self.username:
            config["username"] = self.username
        if self.password:
            config["password"] = self.password
        return config

    def __hash__(self) -> int:
        return hash((self.server, self.username, self.password))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Proxy):
            return NotImplemented
        return (
            self.server == other.server
            and self.username == other.username
            and self.password == other.password
        )

    def __str__(self) -> str:
        return self.server


class ProxyProvider(ABC):
    """代理 IP 提供者抽象基类。

    子类需实现：
        _do_get_proxy() → Proxy | None
        可选覆盖 mark_bad() / mark_used() 以实现自定义池管理。
    """

    @abstractmethod
    def _do_get_proxy(self) -> Proxy | None:
        """从代理源获取一个可用 IP（内部实现）。

        Returns:
            Proxy 实例，无可用 IP 时返回 None。
        """
        ...

    def get_proxy(self) -> Proxy | None:
        """对外接口：获取一个代理。默认转发到 _do_get_proxy。"""
        return self._do_get_proxy()

    def mark_bad(self, proxy: Proxy) -> None:
        """标记代理失效（风控/超时/无数据），永不再用。基类默认空操作。"""

    def mark_used(self, proxy: Proxy) -> None:
        """标记代理已使用（供池管理计数，如限制单 IP 最大使用次数）。基类默认空操作。"""

    def remaining(self) -> int:
        """剩余可用代理数；-1 表示无限制。"""
        return -1


class StaticProxyProvider(ProxyProvider):
    """
    静态代理列表 — 从固定 IP 列表中顺序轮询。

    适合：
        - 本地测试
        - 代理服务器固定不变的场景
        - 小规模采集（几条到几十条商品）

    不支持认证的简单格式：
        StaticProxyProvider(["http://1.2.3.4:8080", "socks5://5.6.7.8:1080"])

    支持认证格式（URL 编码）：
        StaticProxyProvider(["http://user:pass@1.2.3.4:8080"])
    """

    def __init__(self, proxy_urls: list[str]):
        """
        Args:
            proxy_urls: 代理 URL 列表。
                格式：http://host:port 或 http://user:pass@host:port
        """
        self._lock = Lock()
        self._proxies: list[Proxy] = []
        self._index = 0
        self._bad: set[Proxy] = set()

        for url in proxy_urls:
            self._proxies.append(self._parse_url(url))

    @staticmethod
    def _parse_url(url: str) -> Proxy:
        """解析代理 URL 为 Proxy 对象。"""
        from urllib.parse import urlparse, unquote

        parsed = urlparse(url)
        server = f"{parsed.scheme}://{parsed.hostname}:{parsed.port}"

        username = unquote(parsed.username) if parsed.username else None
        password = unquote(parsed.password) if parsed.password else None

        return Proxy(server=server, username=username, password=password)

    def _do_get_proxy(self) -> Proxy | None:
        with self._lock:
            available = [p for p in self._proxies if p not in self._bad]
            if not available:
                return None

            # 轮询
            proxy = available[self._index % len(available)]
            self._index = (self._index + 1) % len(available)
            return proxy

    def mark_bad(self, proxy: Proxy) -> None:
        with self._lock:
            self._bad.add(proxy)

    def remaining(self) -> int:
        with self._lock:
            available = len([p for p in self._proxies if p not in self._bad])
            return available


class MultiApiProxyProvider(ProxyProvider):
    """
    多 API 随机调度 — 持有多个代理 API 链接，每次随机选一个调。

    用法：
        provider = MultiApiProxyProvider([
            "https://api.xxx.com?area=330000&...",
            "https://api.xxx.com?area=310000&...",
        ], protocol="http")
    """

    def __init__(
        self,
        api_urls: list[str],
        protocol: str = "http",
        request_timeout: float = 10.0,
    ):
        import random as _random
        self._api_urls = api_urls
        self._protocol = protocol
        self._request_timeout = request_timeout
        self._random = _random

    def _do_get_proxy(self) -> Proxy | None:
        url = self._random.choice(self._api_urls)
        return ApiProxyProvider(url, self._protocol, self._request_timeout)._do_get_proxy()

    def mark_bad(self, proxy: Proxy) -> None:
        pass

    def remaining(self) -> int:
        return -1


class ApiProxyProvider(ProxyProvider):
    """
    动态 API 提取代理 — 每次调用 get_proxy() 向代理服务商 API 请求新 IP。

    适合：
        - 极客IP、快代理、青果等 API 提取型服务
        - 按次/按时计费的动态 IP

    支持的 API 响应格式（自动检测）：
        JSON 对象格式：
            {"code":0, "data":[{"ip":"1.2.3.4","port":8080}]}
            {"code":0, "data":[{"ip":"1.2.3.4","port":8080,"user":"u","pass":"p"}]}
        JSON 字符串格式：
            {"code":0, "data":["1.2.3.4:8080"]}
            {"code":0, "data":["user:pass@1.2.3.4:8080"]}
        TXT 格式：
            1.2.3.4:8080
            user:pass@1.2.3.4:8080
    """

    def __init__(
        self,
        api_url: str,
        protocol: str = "http",
        request_timeout: float = 10.0,
    ):
        """
        Args:
            api_url: 完整的 API 提取 URL（含 key、num、format 等参数）。
            protocol: 代理协议（http / socks5），用于拼接 server URL。
            request_timeout: API 请求超时秒数。
        """
        self._api_url = api_url
        self._protocol = protocol
        self._request_timeout = request_timeout
        self._bad: set[Proxy] = set()

    def _do_get_proxy(self) -> Proxy | None:
        """调用 API 获取一个代理 IP。"""
        import json
        import urllib.request

        try:
            req = urllib.request.Request(
                self._api_url,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            with urllib.request.urlopen(req, timeout=self._request_timeout) as resp:
                raw = resp.read().decode("utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠ 代理 API 请求失败: {e}")
            return None

        # 尝试 JSON 解析
        try:
            data = json.loads(raw)
            return self._parse_json_response(data)
        except json.JSONDecodeError:
            pass

        # 尝试 TXT 格式（每行一个 IP）
        return self._parse_txt_response(raw)

    def _parse_json_response(self, data: dict) -> Proxy | None:
        """解析极客IP / 通用 JSON 响应。

        兼容格式（自动检测）：
            极客IP:  {"code":0, "data":{"list":[{"ip":"...","port":...,"account":"...","password":"..."}]}}
            通用:    {"code":0, "data":[{"ip":"...","port":...,"user":"...","pass":"..."}]}
            通用:    {"code":0, "data":["user:pass@ip:port"]}
            TXT:     1.2.3.4:8080
        """
        code = data.get("code", -1)
        if code != 0:
            message = data.get("message", "未知错误")
            print(f"  ⚠ 代理 API 返回错误 (code={code}): {message}")
            return None

        items = data.get("data")
        if not items:
            print(f"  ⚠ 代理 API 返回空数据: {data}")
            return None

        # 格式 0: 极客IP — data 是对象，list 在 data.list 里
        if isinstance(items, dict):
            items = items.get("list") or items.get("data") or []
            if isinstance(items, dict):
                items = [items]

        if not isinstance(items, list) or len(items) == 0:
            print(f"  ⚠ 代理 API 返回空数据: {data}")
            return None

        first = items[0]

        # 格式 1: 对象 {"ip":"...", "port":..., "account":"...", "password":"..."}
        if isinstance(first, dict):
            host = first.get("ip", "")
            port = first.get("port", "")
            # 兼容 account/user 和 password/pass 字段名
            username = first.get("account") or first.get("user") or None
            password = first.get("password") or first.get("pass") or None
            if host and port:
                return Proxy(
                    server=f"{self._protocol}://{host}:{port}",
                    username=username,
                    password=password,
                )

        # 格式 2: 字符串 "ip:port" 或 "user:pass@ip:port"
        if isinstance(first, str):
            return self._parse_string_ip(first)

        print(f"  ⚠ 无法解析代理数据: {first}")
        return None

    def _parse_txt_response(self, raw: str) -> Proxy | None:
        """解析纯文本格式（每行一个 IP）。"""
        for line in raw.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            proxy = self._parse_string_ip(line)
            if proxy:
                return proxy
        return None

    def _parse_string_ip(self, text: str) -> Proxy | None:
        """
        解析 "ip:port" 或 "user:pass@ip:port" 格式。

        也兼容带有协议的格式: "http://user:pass@ip:port"。
        """
        from urllib.parse import urlparse, unquote

        # 如果没带协议前缀，补上
        if "://" not in text:
            text = f"{self._protocol}://{text}"

        try:
            parsed = urlparse(text)
        except Exception:  # noqa: BLE001
            return None

        if not parsed.hostname or not parsed.port:
            return None

        return Proxy(
            server=f"{self._protocol}://{parsed.hostname}:{parsed.port}",
            username=unquote(parsed.username) if parsed.username else None,
            password=unquote(parsed.password) if parsed.password else None,
        )

    def mark_bad(self, proxy: Proxy) -> None:
        """API 提取的 IP 无需特殊拉黑（用完即弃），仅记录。"""
        self._bad.add(proxy)

    def remaining(self) -> int:
        """API 提取模式理论上无限（取决于账户余额）。"""
        return -1
