"""
闲鱼商品详情批量采集器（代理版）

架构:
  proxy_1 → session_1 (探路→_m_h5_tk) → item_1, item_2, ... item_N
  proxy_1 被限 → 切换 proxy_2
  proxy_2 → session_2 (重新探路→新_m_h5_tk) → item_N+1, ...

用法:
  python collector_proxy.py proxies.txt items.txt
  proxies.txt:  一行一个代理  http://user:pass@ip:port
  items.txt:    一行一个商品 URL 或纯 ID
"""

import hashlib
import json
import re
import sys
import time
import requests
from pathlib import Path

APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"
BASE_HEADERS = {
    "accept": "application/json",
    "accept-language": "zh-CN,zh;q=0.9",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "referer": "https://www.goofish.com/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
}

SEED_COOKIES = {
    "cna": "29WCIkP63jACATFdQU7g03K9",
    "t": "4532c56c3abb4551b66a64a64c2a7f9f",
    "tracknick": "tb281733035",
    "sgcookie": "E100gMj7uJwDJ2COWV%2BC1EfXQxo7KPO2Nb%2FX7LYwqLpZK%2FcEyE5zUnBgjuYi%2FYfww44v%2Bpyqk5XOX%2F2rPsnAhp8M%2FZVmyvaWYIa5Cygd%2FanovbdIspqmonpUr%2BsBd3jGhi8B",
    "tfstk": "gmjIHTXaKXcQ6KyLwXyZh_TziS-7QRrqFY9RnTnEeHKKwbBv_6ReY8qWw6ANYBWevQn5aTSFag6oVLBRZJAzKPWhK3x8gS-709Xhxq-T4MiJWcBMF4n87eh4PHzTgSr4byH9VWNVLlrQwFpk6ppJepesWLJJ2pd-JRO9FK0-9_K8CR9Wd2p-J2EtXKJ22QCJ2R69sLKJp_K8COdMejL81d4B99woXNr4WyWhpCi-2MEkRItjz0mlfpTC2_R6FLs6deOvPqRmCMCNeMSHSygpqO7fNaCY_2RdlK16uwNjAs1HeT9ROoDX6M65febZ92pXABTAvEE7nOTR5GtFv70cQOOplh7aSW8yA6_DieUgs_66T_IBWXNwaZWNvF1Y_c1kPaIeXMFTcgkj0I_JZ4M6o096gRwsr4xDdtd7093J9epMQiy_CXgkJdv6gRwsr4YpIdS4CRGIr",
    "isg": "BDU14aips-bLnNdawLOAtGMWRLHvsunErGCEH7das6z7jlWAfwYdlESN3FK4zgF8",
    "cookie2": "1328fa1735172da96cc038ed5598d566",
    "_samesite_flag_": "true",
    "_tb_token_": "57963316e8b57",
    "mtop_partitioned_detect": "1",
}

# ── 工具函数 ──────────────────────────────────

def utc_ms() -> str:
    return str(int(time.time() * 1000))


def compute_sign(token: str, t: str, data: dict) -> str:
    data_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()


def extract_item_id(raw: str) -> str | None:
    raw = raw.strip()
    if raw.isdigit():
        return raw
    m = re.search(r"[?&]id=(\d+)", raw)
    if m:
        return m.group(1)
    return None


def load_lines(path: str) -> list[str]:
    p = Path(path)
    if p.is_file():
        return [l.strip() for l in open(path, encoding="utf-8") if l.strip()]
    return [path]


# ── Session 工厂 ──────────────────────────────

def create_session(proxy: str | None = None) -> requests.Session:
    """创建带代理和种子 cookie 的 session"""
    s = requests.Session()
    s.headers.update(BASE_HEADERS)
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    for k, v in SEED_COOKIES.items():
        s.cookies.set(k, v, domain=".goofish.com")
    return s


def probe_token(session: requests.Session) -> str:
    """探路：用给定 session 获取 _m_h5_tk，返回 token"""
    t = utc_ms()
    params = {
        "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": "0" * 32,
        "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
        "dataType": "json", "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
    }
    data = {"data": '{"itemId":"1011869458356"}'}

    r = session.post(API_URL, params=params, data=data, timeout=15)
    set_cookie = r.headers.get("Set-Cookie", "")

    m_h5_tk = None
    m_h5_tk_enc = None
    for part in set_cookie.replace(", ", ",").split(","):
        if "_m_h5_tk=" in part:
            m_h5_tk = part.split("_m_h5_tk=")[1].split(";")[0]
        if "_m_h5_tk_enc=" in part:
            m_h5_tk_enc = part.split("_m_h5_tk_enc=")[1].split(";")[0]

    if not m_h5_tk:
        m_h5_tk = session.cookies.get("_m_h5_tk")
    if not m_h5_tk:
        raise RuntimeError(f"探路失败：未获取到 _m_h5_tk (Set-Cookie={set_cookie[:150]})")

    session.cookies.set("_m_h5_tk", m_h5_tk, domain=".goofish.com")
    if m_h5_tk_enc:
        session.cookies.set("_m_h5_tk_enc", m_h5_tk_enc, domain=".goofish.com")

    return m_h5_tk.split("_")[0]


# ── 采集器（代理感知） ─────────────────────────

class ProxyCollector:
    def __init__(self, proxies: list[str], output: str = "data/output.json"):
        self.proxies = proxies           # 代理池
        self.proxy_idx = 0               # 当前代理索引
        self.output = output
        self.results: list[dict] = []    # 已采集结果
        self._load_checkpoint()

        self.session: requests.Session | None = None
        self.token: str | None = None

    def _load_checkpoint(self):
        """加载已有结果，支持断点续采"""
        p = Path(self.output)
        if p.is_file():
            with open(p, encoding="utf-8") as f:
                self.results = json.load(f)
            print(f"[*] 加载已有 {len(self.results)} 条结果")

    def _save(self):
        Path(self.output).parent.mkdir(parents=True, exist_ok=True)
        with open(self.output, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)

    def _collected_ids(self) -> set:
        return {r.get("itemId") for r in self.results}

    def _next_proxy(self) -> str | None:
        """获取下一个可用代理，没有则返回 None"""
        if self.proxy_idx >= len(self.proxies):
            return None
        proxy = self.proxies[self.proxy_idx]
        self.proxy_idx += 1
        return proxy

    def _new_session(self) -> bool:
        """用下一个代理创建 session 并探路。成功 True，无可用的代理 False"""
        while True:
            proxy = self._next_proxy()
            if proxy is None:
                return False
            print(f"  [代理] 尝试 {proxy[:60]}...")
            try:
                self.session = create_session(proxy)
                self.token = probe_token(self.session)
                print(f"  [代理] ✅ 探路成功 token={self.token[:8]}...")
                return True
            except Exception as e:
                print(f"  [代理] ❌ 失败: {e}")
                continue

    def collect(self, item_ids: list[str], delay: float = 1.5):
        """批量采集，代理死了自动切换"""
        # 去重、去已采集
        new_ids = [i for i in item_ids if i not in self._collected_ids()]
        total = len(new_ids)
        print(f"[*] 待采集: {total} 个商品\n")

        if not new_ids:
            print("[*] 没有新商品需要采集")
            return

        if self.session is None:
            if not self._new_session():
                print("[!] 无可用代理")
                return

        collected = 0
        for i, item_id in enumerate(new_ids, 1):
            # 重试循环（当前 IP 死了就换）
            for attempt in range(len(self.proxies) - self.proxy_idx + 2):
                try:
                    data_dict = {"itemId": item_id}
                    t = utc_ms()
                    s = compute_sign(self.token, t, data_dict)
                    params = {
                        "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": s,
                        "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
                        "dataType": "json", "timeout": "20000",
                        "api": "mtop.taobao.idle.pc.detail",
                        "sessionOption": "AutoLoginOnly",
                    }
                    body = {"data": json.dumps(data_dict, separators=(",", ":"))}

                    r = self.session.post(API_URL, params=params, data=body, timeout=15)
                    result = r.json()
                    ret = result.get("ret", [])
                    ret_code = ret[0] if ret else ""

                    if isinstance(ret_code, str) and ret_code.startswith("SUCCESS"):
                        item = result.get("data", {}).get("itemDO", {})
                        record = {
                            "itemId": item_id,
                            "title": item.get("title", ""),
                            "price": item.get("soldPrice", ""),
                            "minPrice": item.get("minPrice", ""),
                            "maxPrice": item.get("maxPrice", ""),
                            "status": item.get("itemStatusStr", ""),
                            "desc": item.get("desc", ""),
                            "wantCnt": item.get("wantCnt", 0),
                            "browseCnt": item.get("browseCnt", 0),
                            "images": [img.get("url", "") for img in item.get("imageInfos", [])],
                            "tags": [tag.get("text", "") for tag in item.get("commonTags", [])],
                            "transportFee": item.get("transportFee", ""),
                            "gmtCreate": item.get("gmtCreate", ""),
                            "sellerId": item.get("trackParams", {}).get("sellerId", ""),
                        }
                        self.results.append(record)
                        collected += 1
                        print(f"[{i}/{total}] ✅ {record['title'][:35]}  ¥{record['price']}")
                        self._save()
                        break

                    elif "RGV587" in ret_code or "TOKEN" in ret_code.upper():
                        # IP 被限或 token 过期 → 换代理
                        print(f"[{i}/{total}] 🔄 被限/过期，换代理...")
                        if not self._new_session():
                            print(f"[{i}/{total}] ❌ 无可用代理，跳过")
                            self.results.append({"itemId": item_id, "error": "no_proxy"})
                            self._save()
                            break
                        # 换好代理后重试同一个 item_id
                        continue

                    else:
                        print(f"[{i}/{total}] ❌ {ret_code[:50]}")
                        self.results.append({"itemId": item_id, "error": ret_code})
                        self._save()
                        break

                except (requests.RequestException, OSError) as e:
                    print(f"[{i}/{total}] 🔄 连接失败({type(e).__name__})，换代理...")
                    if not self._new_session():
                        print(f"[{i}/{total}] ❌ 无可用代理")
                        self.results.append({"itemId": item_id, "error": "no_proxy"})
                        self._save()
                        break
                    continue

            if i < total:
                time.sleep(delay)

        print(f"\n[*] 完成: {collected}/{total} 新采集 → {self.output}")


# ── CLI ────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    proxy_path = sys.argv[1]
    items_path = sys.argv[2]

    proxies = load_lines(proxy_path)
    item_lines = load_lines(items_path)
    item_ids = []
    for line in item_lines:
        iid = extract_item_id(line)
        if iid:
            item_ids.append(iid)

    print(f"[*] 代理: {len(proxies)} 个")
    print(f"[*] 商品: {len(item_ids)} 个")

    collector = ProxyCollector(proxies)
    collector.collect(item_ids, delay=1.5)
