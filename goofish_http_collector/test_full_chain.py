"""全链路：浏览器(代理)拿种子 → requests(代理)发 API"""
import hashlib, json, time, requests
from scrapling.fetchers import StealthySession

# ── 1. 获取代理 ──────────────────────────────
print("[1/4] 获取代理...")
r = requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json",
    "area": "330000", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
proxies = {"http": proxy_url, "https": proxy_url}
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# ── 2. 浏览器过代理拿种子 cookie ─────────────
print("[2/4] 浏览器(代理)获取种子 cookie...")
with StealthySession(headless=True, proxy={
    "server": f"http://{info['ip']}:{info['port']}",
    "username": info["account"],
    "password": info["password"],
}) as bs:
    bs.fetch("https://www.goofish.com/")
    time.sleep(3)
    page = bs.fetch("https://www.goofish.com/")
    cookies_dict = {c["name"]: c["value"] for c in page.cookies}
    m_h5_tk = cookies_dict.get("_m_h5_tk", "")
    token = m_h5_tk.split("_")[0] if m_h5_tk else ""
    # 转成 requests 兼容的 cookie dict
    cookies = {k: v for k, v in cookies_dict.items()}
print(f"     {len(cookies)} cookies, token={token[:16] if token else '❌'}")

if not token:
    print("[!] 失败")
    exit(1)

# ── 3. 签名 ──────────────────────────────────
APP_KEY = "34839810"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()
print(f"[3/4] 签名完成")

# ── 4. requests + 代理发 API ─────────────────
print(f"[4/4] requests(代理) → 商品详情...")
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
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
    },
    cookies=cookies,
    data={"data": data_str},
    proxies=proxies,
    timeout=15,
)

result = r2.json()
ret = result.get("ret", [])
ret_code = ret[0] if ret else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉🎉🎉 全链路通了！")
    print(f"   标题: {item.get('title', '?')[:50]}")
    print(f"   价格: ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
else:
    print(f"     body: {r2.text[:300]}")
