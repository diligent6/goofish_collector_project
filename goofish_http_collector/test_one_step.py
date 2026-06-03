"""完整测试：新种子 cookie → 一步取详情"""
import hashlib, json, time
from scrapling.fetchers import StealthySession, FetcherSession

print("[*] 启动浏览器获取新种子 cookie...")
with StealthySession(headless=True) as bs:
    bs.fetch("https://www.goofish.com/")
    time.sleep(2)  # 等 JS 执行完
    
    page = bs.fetch("https://www.goofish.com/")
    cookies_list = page.cookies
    cookies = {}
    for c in cookies_list:
        cookies[c["name"]] = c["value"]
    
    seed = "; ".join(f"{k}={v}" for k, v in cookies.items())
    
    token = cookies.get("_m_h5_tk", "").split("_")[0]
    print(f"[*] seed: {len(cookies)} cookies, token={token[:16]}...")

# 等一会避免限流
print("[*] 冷却 3 秒...")
time.sleep(3)

# 发起 API 请求
APP_KEY = "34839810"
data_dict = {"itemId": "1039897815953"}
t = str(int(time.time() * 1000))
data_str = json.dumps(data_dict, separators=(",", ":"))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

with FetcherSession(impersonate="chrome") as s:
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
    )

    result = r.json()
    ret = result.get("ret", [])
    ret_code = ret[0] if ret else ""
    print(f"ret: {ret_code}")

    if "SUCCESS" in str(ret_code):
        item = result.get("data", {}).get("itemDO", {})
        print(f"\n✅ {item.get('title', '?')[:50]}")
        print(f"   ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
        print(f"\n🎉 一步法验证成功！浏览器 cookie + 动态签名 = 直接拿数据")
    else:
        print(f"body: {r.text[:300]}")
