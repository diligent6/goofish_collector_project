"""用浏览器获取的种子 cookie 直接调 API（无 x5sec）"""
import hashlib, json, time
from scrapling.fetchers import FetcherSession

# 读取浏览器获取的 cookie
with open("data/seed_cookies.txt") as f:
    seed = f.read()

APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"

# 从 cookie 提取 _m_h5_tk 的 token
m_h5_tk = None
for item in seed.split("; "):
    if item.startswith("_m_h5_tk="):
        m_h5_tk = item.split("=", 1)[1]
        break

if not m_h5_tk:
    print("[!] 未找到 _m_h5_tk")
    exit(1)

token = m_h5_tk.split("_")[0]
print(f"[*] token: {token[:16]}...")

# 动态签名
data_dict = {"itemId": "1039897815953"}
t = str(int(time.time() * 1000))
data_str = json.dumps(data_dict, separators=(",", ":"))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

with FetcherSession(impersonate="chrome") as s:
    r = s.post(
        API_URL,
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
            "cookie": seed,
        },
        data={"data": data_str},
    )

    result = r.json()
    ret = result.get("ret", [])
    ret_code = ret[0] if ret else ""
    print(f"ret: {ret_code}")

    if "SUCCESS" in str(ret_code):
        item = result.get("data", {}).get("itemDO", {})
        print(f"✅ {item.get('title', '?')[:50]}  ¥{item.get('soldPrice')}")
    else:
        # 检查响应头的 Set-Cookie
        sc = r.headers.get("Set-Cookie", "")
        print(f"Set-Cookie: {sc[:200]}")
        print(f"body: {r.text[:300]}")
