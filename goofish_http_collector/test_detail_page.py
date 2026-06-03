"""代理浏览器 → 首页+详情页 → 触发x5sec"""
import time
import requests as plain_requests
from scrapling.fetchers import StealthySession

print("[1/2] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json", "area": "330000",
    "protocol": 1, "mode": 2, "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_cfg = {"server": f"http://{info['ip']}:{info['port']}",
             "username": info["account"], "password": info["password"]}
print(f"     {info['ip']}:{info['port']} ({info['net']})")

print("[2/2] StealthySession 代理...")
with StealthySession(headless=True, proxy=proxy_cfg) as bs:
    # 首页
    print("     首页...")
    bs.fetch("https://www.goofish.com/")
    time.sleep(5)
    c1 = {c["name"]: c["value"] for c in bs.fetch("https://www.goofish.com/").cookies}
    print(f"     首页后: {len(c1)} cookies, _m_h5_tk={'✅' if c1.get('_m_h5_tk') else '❌'}, x5sec={'✅' if c1.get('x5sec') else '❌'}")

    # 商品详情页（触发更多API调用）
    print("     详情页...")
    try:
        bs.fetch("https://www.goofish.com/item?id=1039897815953")
    except:
        pass
    time.sleep(8)

    # 检查
    c2 = {c["name"]: c["value"] for c in bs.fetch("https://www.goofish.com/").cookies}
    print(f"     详情页后: {len(c2)} cookies")
    for k in ["_m_h5_tk","x5sec","x5sectag","isg","cna","cookie2","tfstk","_tb_token_"]:
        print(f"       {'✅' if c2.get(k) else '❌'} {k}")

    if c2.get("x5sec"):
        cookie_str = "; ".join(f"{k}={v}" for k, v in c2.items())
        with open("data/proxy_full_cookies.txt", "w") as f:
            f.write(cookie_str)
        print(f"\n🎉🎉🎉 拿到x5sec了！已保存 data/proxy_full_cookies.txt")
    else:
        print("\n[!] 仍无x5sec")
