"""无代理全链路：浏览器拿种子 → requests 直连 API"""
import hashlib, json, time, requests
from scrapling.fetchers import StealthySession

print("[1/3] 浏览器获取种子 cookie（直连）...")
with StealthySession(headless=True) as bs:
    bs.fetch("https://www.goofish.com/")
    time.sleep(3)
    page = bs.fetch("https://www.goofish.com/")
    cookies_dict = {c["name"]: c["value"] for c in page.cookies}
    cookies = {k: v for k, v in cookies_dict.items()}
    m_h5_tk = cookies_dict.get("_m_h5_tk", "")
    token = m_h5_tk.split("_")[0]

print(f"     {len(cookies)} cookies, token={token[:16]}")

# 签名
APP_KEY = "34839810"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

# 等几秒避免限流
print("[2/3] 冷却 5 秒...")
time.sleep(5)

# API 请求
print("[3/3] 直连请求...")
r = requests.post(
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
    timeout=15,
)

result = r.json()
ret_code = result.get("ret", [])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉 成功！")
    print(f"   标题: {item.get('title', '?')[:50]}")
    print(f"   价格: ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
else:
    print(f"     body前200: {r.text[:200]}")
