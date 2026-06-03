"""最终方案：Scrapling 直连带cookie → curl_cffi 代理调API"""
import hashlib, json, time
import requests as plain_requests
from scrapling.fetchers import StealthySession
from curl_cffi import requests as curl_requests

# ── 1. Scrapling 直连获取全量 cookie ──────────
print("[1/3] Scrapling StealthySession 直连...")
with StealthySession(headless=True) as bs:
    bs.fetch("https://www.goofish.com/")
    time.sleep(5)
    page = bs.fetch("https://www.goofish.com/")
    cookies = {c["name"]: c["value"] for c in page.cookies}

m_h5_tk = cookies.get("_m_h5_tk", "")
token = m_h5_tk.split("_")[0] if m_h5_tk else ""
print(f"     {len(cookies)} cookies, token={token[:16] if token else '❌'}")
if not token: exit(1)

# ── 2. 代理 ──────────────────────────────────
print("[2/3] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json", "area": "330000",
    "protocol": 1, "mode": 2, "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# ── 3. curl_cffi 代理 API ────────────────────
APP_KEY = "34839810"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())

print("[3/3] curl_cffi(Chrome124) + 代理...")
s = curl_requests.Session(impersonate="chrome124")
s.proxies = {"http": proxy_url, "https": proxy_url}
r2 = s.post(
    "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/",
    params={"jsv":"2.7.2","appKey":APP_KEY,"t":t,"sign":sign,"v":"1.0",
            "type":"originaljson","accountSite":"xianyu","dataType":"json",
            "timeout":"20000","api":"mtop.taobao.idle.pc.detail",
            "sessionOption":"AutoLoginOnly"},
    headers={"accept":"application/json","content-type":"application/x-www-form-urlencoded",
             "origin":"https://www.goofish.com","referer":"https://www.goofish.com/",
             "cookie":cookie_str},
    data={"data":data_str}, timeout=30)

result = r2.json()
ret_code = result.get("ret",[])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result["data"]["itemDO"]
    print(f"\n🎉🎉🎉")
    print(f"   标题: {item['title'][:50]}")
    print(f"   价格: ¥{item['soldPrice']}  {item['itemStatusStr']}")
else:
    print(f"     body: {r2.text[:200]}")
