"""代理浏览器长等待：等 JS 跑完所有 API 调用拿到 x5sec"""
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
print(f"     {info['ip']}:{info['port']} ({info['net']}) 剩余: {info['expired']}")

# ── 2. Playwright 代理长等待 ─────────────────
print("[2/3] 浏览器代理（等待30秒让JS完成）...")
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, proxy={
        "server": proxy_server,
        "username": info["account"], "password": info["password"],
    })
    ctx = browser.new_context()
    page = ctx.new_page()

    try:
        page.goto("https://www.goofish.com/", timeout=60000)
        print("     HTML加载完成")
    except Exception as e:
        print(f"     HTML加载: {str(e)[:60]}")

    # 长等待——让 JS 初始化、触发 API 调用、完成 x5sec 计算
    for i in range(6):
        time.sleep(5)
        cookies_now = ctx.cookies()
        names = [c["name"] for c in cookies_now]
        key_found = [n for n in names if n in ["_m_h5_tk", "x5sec", "cna", "isg"]]
        print(f"     +{5*(i+1)}s: {len(cookies_now)} cookies, 关键: {key_found}")

    cookies = {c["name"]: c["value"] for c in ctx.cookies()}
    browser.close()

token = cookies.get("_m_h5_tk", "").split("_")[0] if cookies.get("_m_h5_tk") else ""

print(f"\n     最终: token={token[:16] if token else '❌'}")
for k in ["_m_h5_tk", "x5sec", "isg", "cna", "cookie2", "tfstk", "_tb_token_", "xlly_s"]:
    print(f"       {'✅' if cookies.get(k) else '❌'} {k}")

if not token:
    print("[!] 代理浏览器无法获取 _m_h5_tk，js API调用被代理阻断")
    exit(1)

cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())

# ── 3. curl_cffi 同代理 API ──────────────────
APP_KEY = "34839810"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

print(f"[3/3] curl_cffi 同代理...")
s = curl_requests.Session(impersonate="chrome124")
s.proxies = {"http": proxy_url, "https": proxy_url}
r2 = s.post(
    "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/",
    params={
        "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": sign,
        "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
        "dataType": "json", "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
    },
    headers={
        "accept": "application/json",
        "content-type": "application/x-www-form-urlencoded",
        "origin": "https://www.goofish.com",
        "referer": "https://www.goofish.com/",
        "cookie": cookie_str,
    },
    data={"data": data_str},
    timeout=30,
)

result = r2.json()
ret_code = result.get("ret", [])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉🎉🎉 {item.get('title', '?')[:50]}")
    print(f"   ¥{item.get('soldPrice')} {item.get('itemStatusStr')}")
else:
    print(f"     body: {r2.text[:200]}")
