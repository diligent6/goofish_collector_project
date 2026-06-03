"""代理 + 浏览器种子 cookie → 一步取详情"""
import hashlib, json, time, requests
from scrapling.fetchers import StealthySession, FetcherSession

# 1. 获取代理
print("[1/3] 获取代理 IP...")
r = requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 1, "format": "json",
    "area": "all", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}, timeout=15)
proxy_info = r.json()["data"]["list"][0]
proxy_url = f"http://{proxy_info['account']}:{proxy_info['password']}@{proxy_info['ip']}:{proxy_info['port']}"
print(f"     {proxy_info['ip']}:{proxy_info['port']} ({proxy_info['net']})")

# 2. 获取种子 cookie
print("[2/3] 浏览器获取种子 cookie...")
with StealthySession(headless=True) as bs:
    bs.fetch("https://www.goofish.com/")
    time.sleep(2)
    page = bs.fetch("https://www.goofish.com/")
    cookies = {c["name"]: c["value"] for c in page.cookies}
    seed = "; ".join(f"{k}={v}" for k, v in cookies.items())
    token = cookies["_m_h5_tk"].split("_")[0]
print(f"     token={token[:16]}...")

# 3. 通过代理发 API 请求
print("[3/3] 通过代理请求详情...")
APP_KEY = "34839810"
data_dict = {"itemId": "1039897815953"}
t = str(int(time.time() * 1000))
data_str = json.dumps(data_dict, separators=(",", ":"))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

# FetcherSession 设置代理
with FetcherSession(impersonate="chrome") as s:
    # 通过设置底层 curl 的代理
    r = s.post(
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
            "cookie": seed,
        },
        data={"data": data_str},
        proxy=proxy_url,  # ← Scrapling 支持 proxy 参数
    )

    result = r.json()
    ret = result.get("ret", [])
    ret_code = ret[0] if ret else ""
    print(f"ret: {ret_code}")

    if "SUCCESS" in str(ret_code):
        item = result.get("data", {}).get("itemDO", {})
        print(f"\n✅ {item.get('title', '?')[:50]}")
        print(f"   ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
        print(f"\n🎉 代理 + 种子 cookie + 动态签名 = 成功！")
    else:
        print(f"body: {r.text[:300]}")
