"""Playwright 原生过代理：长超时，等 JS 跑完"""
import hashlib, json, time
import requests as plain_requests
from playwright.sync_api import sync_playwright
from curl_cffi import requests as curl_requests

# ── 1. 代理 ──────────────────────────────────
print("[1/3] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json",
    "area": "330000", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
proxy_server = f"http://{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# ── 2. Playwright 过代理 ─────────────────────
print("[2/3] Playwright 过代理...")
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, proxy={
        "server": proxy_server,
        "username": info["account"],
        "password": info["password"],
    })
    context = browser.new_context()
    page = context.new_page()

    try:
        page.goto("https://www.goofish.com/", timeout=90000)
        print("     页面加载完成")
    except Exception as e:
        print(f"     页面加载超时但继续: {str(e)[:80]}")

    # 等 JS 跑完
    time.sleep(8)

    cookies = {c["name"]: c["value"] for c in context.cookies()}
    token = cookies.get("_m_h5_tk", "").split("_")[0] if cookies.get("_m_h5_tk") else ""
    
    print(f"     {len(cookies)} cookies, token={token[:16] if token else '❌'}")
    for k in ["_m_h5_tk", "x5sec", "isg", "tfstk", "cna", "cookie2", "xlly_s"]:
        print(f"       {'✅' if cookies.get(k) else '❌'} {k}")

    browser.close()

if not token:
    print("[!] 无 _m_h5_tk")
    exit(1)

cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())

# ── 3. curl_cffi 同代理 ──────────────────────
APP_KEY = "34839810"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

print("[3/3] curl_cffi + 代理...")
s = curl_requests.Session(impersonate="chrome124")
s.proxies = {"http": proxy_url, "https": proxy_url}
s.headers.update({
    "accept": "application/json",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "referer": "https://www.goofish.com/",
})

r2 = s.post(
    "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/",
    params={
        "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": sign,
        "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
        "dataType": "json", "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
    },
    headers={"cookie": cookie_str},
    data={"data": data_str},
    timeout=30,
)

result = r2.json()
ret_code = result.get("ret", [])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉 标题: {item.get('title', '?')[:50]}")
    print(f"   价格: ¥{item.get('soldPrice')}")
else:
    print(f"     body前200: {r2.text[:200]}")
