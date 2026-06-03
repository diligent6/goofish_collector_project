"""Scrapling StealthySession + solve_cloudflare + 代理 → 全自动获取 x5sec"""
import json, time
import requests as plain_requests
from scrapling.fetchers import StealthySession, FetcherSession

# ── 代理 ─────────────────────────────────────
print("[1/3] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json", "area": "330000",
    "protocol": 1, "mode": 2, "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_url = f"http://{info['account']}:{info['password']}@{info['ip']}:{info['port']}"
proxy_server = f"http://{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# ── StealthySession + solve_cloudflare + 代理 ─
print("[2/3] StealthySession(solve_cloudflare=True) + 代理...")
try:
    with StealthySession(
        headless=True,
        solve_cloudflare=True,
        proxy={
            "server": proxy_server,
            "username": info["account"],
            "password": info["password"],
        },
    ) as bs:
        print("     访问首页...")
        bs.fetch("https://www.goofish.com/", google_search=False)
        print("     等待 JS 和 API 调用完成(10s)...")
        time.sleep(10)

        # 再导航一次确保 cookie 全量
        page = bs.fetch("https://www.goofish.com/")
        cookies = {c["name"]: c["value"] for c in page.cookies}

        print(f"     {len(cookies)} cookies:")
        for k in ["_m_h5_tk", "x5sec", "x5sectag", "isg", "cna", "cookie2",
                   "tfstk", "_tb_token_", "xlly_s", "t", "tracknick"]:
            print(f"       {'✅' if cookies.get(k) else '❌'} {k}")
except Exception as e:
    print(f"     [!] 异常: {e}")
    exit(1)

m_h5_tk = cookies.get("_m_h5_tk", "")
token = m_h5_tk.split("_")[0] if m_h5_tk else ""

if not token:
    print("[!] 无 _m_h5_tk")
    exit(1)

# ── 保存 cookie ──────────────────────────────
cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
with open("data/proxy_cookies.txt", "w") as f:
    f.write(cookie_str)
print(f"\n[✓] 已保存 {len(cookies)} cookies → data/proxy_cookies.txt")
print(f"    token={token[:16]}, x5sec={'✅' if cookies.get('x5sec') else '❌'}")
