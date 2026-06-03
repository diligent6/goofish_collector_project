"""
Scrapling 全栈方案：StealthySession 拿 cookie + FetcherSession 代理批量采

流程:
  StealthySession(直连) → goofish首页 → 全量cookie(含_m_h5_tk)
         │
         ▼
  FetcherSession(代理, impersonate=chrome) → 动态签名 → 批量API
"""
import hashlib, json, time
import requests as plain_requests
from scrapling.fetchers import StealthySession, FetcherSession

# ── 配置 ─────────────────────────────────────
APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"
PROXY_API = "https://api.jikip.com/ip-get"
PROXY_PARAMS = {
    "num": 1, "minute": 30, "format": "json",
    "area": "330000", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}


def get_proxy() -> tuple[str, str]:
    """返回 (proxy_url, proxy_server)"""
    r = plain_requests.get(PROXY_API, params=PROXY_PARAMS, timeout=15)
    info = r.json()["data"]["list"][0]
    url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
    server = f"http://{info['ip']}:{info['port']}"
    return url, server, info


def get_seed_cookies() -> dict:
    """StealthySession 直连获取全量 cookie"""
    print("  [浏览器] 启动 StealthySession...")
    with StealthySession(headless=True) as bs:
        bs.fetch("https://www.goofish.com/")
        time.sleep(5)  # JS 初始化
        page = bs.fetch("https://www.goofish.com/")
        return {c["name"]: c["value"] for c in page.cookies}


def fetch_item(item_id: str, cookies: dict, token: str,
               proxy_url: str) -> dict | None:
    """FetcherSession 过代理 + 动态签名拿详情"""
    data_str = json.dumps({"itemId": item_id}, separators=(",", ":"))
    t = str(int(time.time() * 1000))
    sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

    cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())

    with FetcherSession(impersonate="chrome") as s:
        r = s.post(API_URL, params={
            "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": sign,
            "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
            "dataType": "json", "timeout": "20000",
            "api": "mtop.taobao.idle.pc.detail",
            "sessionOption": "AutoLoginOnly",
        }, headers={
            "accept": "application/json",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://www.goofish.com",
            "referer": "https://www.goofish.com/",
            "cookie": cookie_str,
        }, data={"data": data_str}, timeout=30, proxies={"http": proxy_url, "https": proxy_url})

    result = r.json()
    ret_code = result.get("ret", [])[0] if result.get("ret") else ""
    print(f"       ret: {ret_code}")

    if "SUCCESS" in str(ret_code):
        item = result.get("data", {}).get("itemDO", {})
        return {
            "itemId": item_id,
            "title": item.get("title", ""),
            "price": item.get("soldPrice", ""),
            "status": item.get("itemStatusStr", ""),
            "wantCnt": item.get("wantCnt", 0),
            "browseCnt": item.get("browseCnt", 0),
        }
    print(f"       body前200: {r.text[:200]}")
    return None


# ── 主流程 ───────────────────────────────────
if __name__ == "__main__":
    print("[1/4] 获取代理...")
    proxy_url, proxy_server, proxy_info = get_proxy()
    print(f"       {proxy_info['ip']}:{proxy_info['port']} ({proxy_info['net']})")

    print("[2/4] 获取种子 cookie...")
    cookies = get_seed_cookies()
    m_h5_tk = cookies.get("_m_h5_tk", "")
    token = m_h5_tk.split("_")[0] if m_h5_tk else ""
    print(f"       {len(cookies)} cookies, token={token[:16] if token else '❌'}")
    if not token:
        print("[!] 未获取到 _m_h5_tk，退出")
        exit(1)

    print("[3/4] 代理请求商品详情...")
    result = fetch_item("1039897815953", cookies, token, proxy_url)

    if result:
        print(f"\n🎉 成功！")
        print(f"   标题: {result['title'][:50]}")
        print(f"   价格: ¥{result['price']}  {result['status']}")
        print(f"   想要: {result['wantCnt']}  浏览: {result['browseCnt']}")
    else:
        print("[!] 失败")
