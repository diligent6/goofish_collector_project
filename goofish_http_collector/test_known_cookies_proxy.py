"""用已知好 cookie 通过代理测试：排除 cookie 问题"""
import hashlib, json, time
import requests as plain_requests
from curl_cffi import requests as curl_requests

# 用户已验证的有效完整 cookie（从 test_recommend.py）
FULL_COOKIE = "cna=29WCIkP63jACATFdQU7g03K9; t=4532c56c3abb4551b66a64a64c2a7f9f; tracknick=tb281733035; sgcookie=E100gMj7uJwDJ2COWV%2BC1EfXQxo7KPO2Nb%2FX7LYwqLpZK%2FcEyE5zUnBgjuYi%2FYfww44v%2Bpyqk5XOX%2F2rPsnAhp8M%2FZVmyvaWYIa5Cygd%2FanovbdIspqmonpUr%2BsBd3jGhi8B; isg=BDU14aips-bLnNdawLOAtGMWRLHvsunErGCEH7das6z7jlWAfwYdlESN3FK4zgF8; cookie2=1328fa1735172da96cc038ed5598d566; _samesite_flag_=true; _tb_token_=57963316e8b57; mtop_partitioned_detect=1; _m_h5_tk=931242d86855c9ea696499589bd0c7ff_1780316724220; _m_h5_tk_enc=03746d8c7593b31d1532891c23a2a8f0; xlly_s=1; x5sec=7b22733b32223a2233666265646630613833353433623239222c22617365727665723b33223a22307c434f6a563964414745497a573236662b2f2f2f2f2f77456144444d774d5451774e6a63334d6a45374d6a4371716432612b502f2f2f2f3842227d; tfstk=gOGmIf90sxybe6SytGPXECUpy_JRcSN_UcCTX5EwUur5DiCx7Gmi4D3AMf3ajcm8VqC9lqQjFD3FMjpb61Vb15-pvBdKkqN__j9gidEjz4awyrWkhFsb15-p25lK3MNsDK2YI-uyrPU_bPoa7_rzVy54_oyN4TzU4lPZb-rz4rac0lz4b88u5ura_5oaaU4g4lPa_curMBp4cflraH9fpqvYn5huo-qEop1NsbfLnku4q1-EZrA_Yqrl_1qF6aQ-rqKcO4Fj_D4KDQ5mxVuIQ8cG4HqsZ4lqQ4sDzW0oevemEn5g2jUgL5yl71uu_xytgWRFqzMrkAljmNfaljhLIkwk71wTaXeELmb6R4P47cwI6H1b0VuIOvFHiMamU2Vl4rBPLwcP1z8taO6_3zauvhKeDir1s1IMrUXe5-z7lkLkrO6_3zauvUYlLFw4PrZd."

TOKEN = "931242d86855c9ea696499589bd0c7ff"
APP_KEY = "34839810"

print("[1/2] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json",
    "area": "330000", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# 动态签名
data_str = '{"itemId":"1039897815953"}'
t = str(int(time.time() * 1000))
sign = hashlib.md5(f"{TOKEN}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

print(f"[2/2] curl_cffi(Chrome124) + 代理 + 完整cookie...")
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
        "cookie": FULL_COOKIE,
    },
    data={"data": data_str},
    timeout=30,
)

result = r2.json()
ret_code = result.get("ret", [])[0] if result.get("ret") else ""
print(f"     ret: {ret_code}")

if "SUCCESS" in str(ret_code):
    item = result.get("data", {}).get("itemDO", {})
    print(f"\n🎉🎉🎉")
    print(f"   标题: {item.get('title', '?')[:50]}")
    print(f"   价格: ¥{item.get('soldPrice')}")
else:
    print(f"     body: {r2.text[:300]}")
