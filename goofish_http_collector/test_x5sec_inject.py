"""混合：浏览器新cookie + 用户的x5sec → 代理API"""
import hashlib, json, time
import requests as plain_requests
from scrapling.fetchers import StealthySession
from curl_cffi import requests as curl_requests

# 用户已验证的 x5sec（可跨IP复用）
USER_X5SEC = "7b22733b32223a2233666265646630613833353433623239222c22617365727665723b33223a22307c434f6a563964414745497a573236662b2f2f2f2f2f77456144444d774d5451774e6a63334d6a45374d6a4371716432612b502f2f2f2f3842227d"

print("[1/3] 浏览器直连获取新cookie...")
with StealthySession(headless=True) as bs:
    bs.fetch("https://www.goofish.com/")
    time.sleep(5)
    page = bs.fetch("https://www.goofish.com/")
    cookies = {c["name"]: c["value"] for c in page.cookies}

# 注入用户 x5sec
cookies["x5sec"] = USER_X5SEC
cookies["xlly_s"] = "1"
token = cookies["_m_h5_tk"].split("_")[0]
cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
print(f"     {len(cookies)} cookies (含x5sec注入), token={token[:16]}")

print("[2/3] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json", "area": "330000",
    "protocol": 1, "mode": 2, "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

print("[3/3] curl_cffi + 代理 + 混合cookie...")
APP_KEY = "34839810"
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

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
    print(f"\n🎉🎉🎉 x5sec可跨IP复用！")
    print(f"   标题: {item['title'][:50]}")
    print(f"   价格: ¥{item['soldPrice']}  {item['itemStatusStr']}")
else:
    print(f"     body: {r2.text[:200]}")
