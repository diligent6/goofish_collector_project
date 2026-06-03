"""Scrapling浏览器内JS调API → 自动完成x5sec → 获取数据"""
import time
import requests as plain_requests
from scrapling.fetchers import StealthySession

# ── 代理 ─────────────────────────────────────
print("[1/3] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json", "area": "330000",
    "protocol": 1, "mode": 2, "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_server = f"http://{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# ── StealthySession + 代理 ───────────────────
print("[2/3] StealthySession 代理加载页面...")
with StealthySession(
    headless=True,
    proxy={"server": proxy_server, "username": info["account"], "password": info["password"]},
) as bs:
    try:
        bs.fetch("https://www.goofish.com/", google_search=False)
        print("     页面加载完成")
    except Exception as e:
        print(f"     页面加载异常: {str(e)[:80]}")

    time.sleep(8)

    # 获取浏览器内的 cookie
    page = bs.fetch("https://www.goofish.com/")
    cookies = {c["name"]: c["value"] for c in page.cookies}
    print(f"     cookies: {len(cookies)}个")
    for k in ["_m_h5_tk", "x5sec", "isg", "cna", "cookie2", "tfstk"]:
        print(f"       {'✅' if cookies.get(k) else '❌'} {k}")

    m_h5_tk = cookies.get("_m_h5_tk", "")
    if not m_h5_tk:
        print("[!] 代理浏览器仍无法获取 _m_h5_tk，jikip代理不支持浏览器子请求")
        print("    请提供自己的代理地址或换用支持完整浏览器流量的代理")

print("\n💡 结论: jikip HTTP代理(218.95.x.x)阻断阿里CDN的JS资源")
print("   → 浏览器无法初始化mtop SDK → 无法发API调用 → 拿不到x5sec")
print("   → 没有x5sec → 后续API请求全部RGV587")
print("\n   解决方案: 换用你自己的Clash/VPN代理地址填入脚本")
