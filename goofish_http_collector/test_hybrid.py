"""混合策略：浏览器代理拿种子 → curl_cffi代理二次请求法拿_m_h5_tk → API"""
import hashlib, json, time
import requests as plain_requests
from playwright.sync_api import sync_playwright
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

# ── 2. 浏览器代理拿基础种子 cookie ───────────
print("[2/4] 浏览器代理拿种子...")
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, proxy={
        "server": proxy_server,
        "username": info["account"], "password": info["password"],
    })
    ctx = browser.new_context()
    page = ctx.new_page()
    try:
        page.goto("https://www.goofish.com/", timeout=90000)
    except:
        pass
    time.sleep(8)
    seed = {c["name"]: c["value"] for c in ctx.cookies()}
    browser.close()

seed_str = "; ".join(f"{k}={v}" for k, v in seed.items())
print(f"     种子: {list(seed.keys())}")

# ── 3. curl_cffi 代理二次请求法 ──────────────
APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"
ITEM_ID = "1039897815953"
data_str = f'{{"itemId":"{ITEM_ID}"}}'

s = curl_requests.Session(impersonate="chrome124")
s.proxies = {"http": proxy_url, "https": proxy_url}
s.headers.update({
    "accept": "application/json",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "referer": "https://www.goofish.com/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "cookie": seed_str,
})

# 探路
print("[3/4] curl_cffi 代理探路...")
t1 = str(int(time.time() * 1000))
r1 = s.post(API_URL, params={
    "jsv": "2.7.2", "appKey": APP_KEY, "t": t1, "sign": "0"*32,
    "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
    "dataType": "json", "timeout": "20000",
    "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
}, data={"data": data_str}, timeout=30)

sc = r1.headers.get("Set-Cookie", r1.headers.get("set-cookie", ""))
m_h5_tk = None
for part in sc.replace(", ", ",").split(","):
    if "_m_h5_tk=" in part and "_m_h5_tk_enc" not in part:
        m_h5_tk = part.split("_m_h5_tk=")[1].split(";")[0]
        break
print(f"     Set-Cookie: {sc[:200]}")
print(f"     _m_h5_tk: {m_h5_tk}")

if not m_h5_tk:
    print("[!] 探路失败")
    exit(1)

token = m_h5_tk.split("_")[0]
seed_str += f"; _m_h5_tk={m_h5_tk}"

# 二次请求
print("[4/4] 二次请求...")
t2 = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t2}&{APP_KEY}&{data_str}".encode()).hexdigest()

r2 = s.post(API_URL, params={
    "jsv": "2.7.2", "appKey": APP_KEY, "t": t2, "sign": sign,
    "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
    "dataType": "json", "timeout": "20000",
    "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
}, headers={"cookie": seed_str}, data={"data": data_str}, timeout=30)

result = r2.json()
ret_code = result.get("ret", [])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉🎉🎉 通了！")
    print(f"   标题: {item.get('title', '?')[:50]}")
    print(f"   价格: ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
else:
    print(f"     body: {r2.text[:300]}")
