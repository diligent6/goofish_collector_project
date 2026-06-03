"""最小化浏览器过代理：拦截图片/CSS/字体，只跑HTML+JS"""
import hashlib, json, time
import requests as plain_requests
from curl_cffi import requests as curl_requests

# ── 1. 代理 ──────────────────────────────────
print("[1/4] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json",
    "area": "330000", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
proxy_server = f"http://{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# ── 2. Playwright 原生（拦截资源）过代理 ──────
print("[2/4] 最小化浏览器过代理...")
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        headless=True,
        proxy={
            "server": proxy_server,
            "username": info["account"],
            "password": info["password"],
        },
    )
    context = browser.new_context()
    page = context.new_page()

    # 拦截不必要资源
    def block_unnecessary(route):
        block_types = {"image", "stylesheet", "font", "media"}
        if route.request.resource_type in block_types:
            route.abort()
        else:
            route.continue_()

    page.route("**/*", block_unnecessary)
    # 额外：确保 h5api 域名不被拦截
    page.unroute("**/*h5api**")

    # 访问首页
    print("     访问首页...")
    page.goto("https://www.goofish.com/", wait_until="domcontentloaded", timeout=30000)
    time.sleep(4)  # JS 执行

    # 获取 cookies
    pw_cookies = context.cookies()
    cookies_dict = {c["name"]: c["value"] for c in pw_cookies}
    m_h5_tk = cookies_dict.get("_m_h5_tk", "")
    token = m_h5_tk.split("_")[0] if m_h5_tk else ""

    print(f"     {len(cookies_dict)} cookies, token={token[:16] if token else '❌'}")
    for k in ["_m_h5_tk", "x5sec", "isg", "tfstk", "cna", "cookie2", "_tb_token_", "xlly_s"]:
        print(f"       {'✅' if cookies_dict.get(k) else '❌'} {k}")

    browser.close()

if not token:
    print("[!] 无 _m_h5_tk")
    exit(1)

# ── 3. curl_cffi 同代理调 API ────────────────
APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

print(f"[3/4] curl_cffi + 代理调 API...")
s = curl_requests.Session(impersonate="chrome124")
s.proxies = {"http": proxy_url, "https": proxy_url}
s.headers.update({
    "accept": "application/json",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "referer": "https://www.goofish.com/",
})

# 通过 Cookie 头传
cookie_str = "; ".join(f"{k}={v}" for k, v in cookies_dict.items())

r2 = s.post(API_URL, params={
    "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": sign,
    "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
    "dataType": "json", "timeout": "20000",
    "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
}, headers={"cookie": cookie_str}, data={"data": data_str}, timeout=30)

result = r2.json()
ret_code = result.get("ret", [])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉🎉🎉 全链路代理 + 资源拦截 = 通了！")
    print(f"   标题: {item.get('title', '?')[:50]}")
    print(f"   价格: ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
else:
    print(f"     body: {r2.text[:300]}")
