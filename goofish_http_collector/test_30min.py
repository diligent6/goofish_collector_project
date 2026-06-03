"""省代理版：浏览器直连带种子 → 只有 API 请求走代理"""
import hashlib, json, time, requests
from scrapling.fetchers import StealthySession

# ── 1. 获取代理（只用1次） ────────────────────
print("[1/3] 获取代理...")
r = requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json",
    "area": "330000", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']}) 存活30min")

# ── 2. 浏览器直连拿种子 cookie ───────────────
print("[2/3] 浏览器直连获取种子 cookie...")
with StealthySession(headless=True) as bs:
    bs.fetch("https://www.goofish.com/")
    time.sleep(3)
    page = bs.fetch("https://www.goofish.com/")
    cookies_dict = {c["name"]: c["value"] for c in page.cookies}
    cookies = {k: v for k, v in cookies_dict.items()}
    token = cookies_dict.get("_m_h5_tk", "").split("_")[0]
print(f"     token={token[:16]}...")

# ── 3. 签名 + 代理请求 ──────────────────────
APP_KEY = "34839810"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

print("[3/3] 代理请求...")
r2 = requests.post(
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
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    },
    cookies=cookies,
    data={"data": data_str},
    proxies={"http": proxy_url, "https": proxy_url},
    timeout=15,
)

result = r2.json()
ret_code = result.get("ret", [])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉🎉🎉 通了！")
    print(f"   标题: {item.get('title', '?')[:50]}")
    print(f"   价格: ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
    print(f"   想要: {item.get('wantCnt')}  浏览: {item.get('browseCnt')}")
else:
    print(f"     body前200: {r2.text[:200]}")
