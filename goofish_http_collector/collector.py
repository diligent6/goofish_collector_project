"""
闲鱼商品详情批量采集器

用法:
  python collector.py items.txt          # 从文件读取 URL/ID 列表
  python collector.py 1011869458356 1048754241238   # 命令行直接传 ID

输入格式支持:
  - 纯商品 ID:  1011869458356
  - 商品链接:   https://www.goofish.com/item?id=1011869458356
  - 短链接:     https://m.tb.cn/h.xxx  (需先解析)
"""

import hashlib
import json
import re
import sys
import time
import requests
from pathlib import Path

# ── 常量 ──────────────────────────────────────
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
    "x5sec": "7b22733b32223a2265313565366531376238333133393262222c22617365727665723b33223a22307c4349322f396441474550362f6d3651444767777a4d4445304d4459334e7a49784f7a457771716e646d766a2f2f2f2f2f41513d3d227d",
}

# ── 工具函数 ──────────────────────────────────

def utc_ms() -> str:
    return str(int(time.time() * 1000))


def compute_sign(token: str, t: str, data: dict) -> str:
    data_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()


def extract_item_id(raw: str) -> str | None:
    """从 URL 或纯 ID 中提取商品 ID"""
    raw = raw.strip()
    # 纯数字 ID
    if raw.isdigit():
        return raw
    # goofish.com/item?id=xxx
    m = re.search(r"[?&]id=(\d+)", raw)
    if m:
        return m.group(1)
    # 其他格式...
    return None


def parse_ids(source: str) -> list[str]:
    """从文件路径或命令行参数解析 ID 列表"""
    path = Path(source)
    if path.is_file():
        with open(path, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
    else:
        lines = [source]
    ids = []
    for line in lines:
        item_id = extract_item_id(line)
        if item_id:
            ids.append(item_id)
        else:
            print(f"[!] 跳过无效行: {line[:60]}")
    return ids


# ── 核心采集器 ───────────────────────────────

class XianyuCollector:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(BASE_HEADERS)
        for k, v in SEED_COOKIES.items():
            self.session.cookies.set(k, v, domain=".goofish.com")
        self._token: str | None = None    # _m_h5_tk 的 token 部分

    def _probe(self) -> str:
        """探路请求：获取 _m_h5_tk，返回 token"""
        t = utc_ms()
        params = {
            "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": "0" * 32,
            "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
            "dataType": "json", "timeout": "20000",
            "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
        }
        data = {"data": '{"itemId":"1011869458356"}'}

        r = self.session.post(API_URL, params=params, data=data)
        set_cookie = r.headers.get("Set-Cookie", "")

        m_h5_tk = None
        m_h5_tk_enc = None
        for part in set_cookie.replace(", ", ",").split(","):
            if "_m_h5_tk=" in part:
                m_h5_tk = part.split("_m_h5_tk=")[1].split(";")[0]
            if "_m_h5_tk_enc=" in part:
                m_h5_tk_enc = part.split("_m_h5_tk_enc=")[1].split(";")[0]

        if not m_h5_tk:
            m_h5_tk = self.session.cookies.get("_m_h5_tk")
        if not m_h5_tk:
            raise RuntimeError("探路失败：未获取到 _m_h5_tk")

        self.session.cookies.set("_m_h5_tk", m_h5_tk, domain=".goofish.com")
        if m_h5_tk_enc:
            self.session.cookies.set("_m_h5_tk_enc", m_h5_tk_enc, domain=".goofish.com")

        token = m_h5_tk.split("_")[0]
        self._token = token
        return token

    def _ensure_token(self):
        """确保有有效 token，没有则探路"""
        if self._token is None:
            self._probe()

    def fetch(self, item_id: str) -> dict | None:
        """获取单个商品详情"""
        self._ensure_token()

        data_dict = {"itemId": item_id}
        t = utc_ms()
        s = compute_sign(self._token, t, data_dict)

        params = {
            "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": s,
            "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
            "dataType": "json", "timeout": "20000",
            "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
        }
        data = {"data": json.dumps(data_dict, separators=(",", ":"), ensure_ascii=False)}

        r = self.session.post(API_URL, params=params, data=data)
        result = r.json()
        ret = result.get("ret", [])
        ret_code = ret[0] if ret else ""

        if isinstance(ret_code, str) and ret_code.startswith("SUCCESS"):
            item = result.get("data", {}).get("itemDO", {})
            return {
                "itemId": item_id,
                "title": item.get("title", ""),
                "price": item.get("soldPrice", ""),
                "minPrice": item.get("minPrice", ""),
                "maxPrice": item.get("maxPrice", ""),
                "status": item.get("itemStatusStr", ""),
                "desc": item.get("desc", ""),
                "wantCnt": item.get("wantCnt", 0),
                "browseCnt": item.get("browseCnt", 0),
                "collectCnt": item.get("collectCnt", 0),
                "gmtCreate": item.get("gmtCreate", ""),
                "images": [img.get("url", "") for img in item.get("imageInfos", [])],
                "tags": [tag.get("text", "") for tag in item.get("commonTags", [])],
                "skuList": item.get("skuList", []),
                "transportFee": item.get("transportFee", ""),
                "sellerId": item.get("trackParams", {}).get("sellerId", ""),
                "raw": result,
            }
        else:
            # token 过期则重置，下次自动重新探路
            if "TOKEN" in ret_code.upper() or "EXPIRE" in ret_code.upper():
                self._token = None
            print(f"[!] itemId={item_id} 失败: {ret_code}")
            return None

    def collect(self, item_ids: list[str], output: str = "output.json",
                delay: float = 1.0) -> list[dict]:
        """批量采集，增量写入文件"""
        results = []
        total = len(item_ids)

        # 先探路一次
        print(f"[*] 探路中...")
        self._probe()
        print(f"[*] token={self._token[:8]}... 开始采集 {total} 个商品\n")

        for i, item_id in enumerate(item_ids, 1):
            print(f"[{i}/{total}] itemId={item_id} ... ", end="", flush=True)
            result = self.fetch(item_id)
            if result:
                results.append(result)
                print(f"✅ {result['title'][:30]} ¥{result['price']}")
            else:
                results.append({"itemId": item_id, "error": True})
                print("❌")

            # 增量保存
            if i % 5 == 0 or i == total:
                with open(output, "w", encoding="utf-8") as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)

            # 间隔延迟
            if i < total:
                time.sleep(delay)

        print(f"\n[*] 完成: {len([r for r in results if 'error' not in r])}/{total} 成功 → {output}")
        return results


# ── CLI ────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    # 收集所有 ID
    all_ids = []
    for arg in sys.argv[1:]:
        all_ids.extend(parse_ids(arg))

    if not all_ids:
        print("[!] 未解析到有效商品 ID")
        sys.exit(1)

    print(f"[*] 解析到 {len(all_ids)} 个商品 ID")

    collector = XianyuCollector()
    collector.collect(all_ids, output="data/output.json", delay=1.5)
