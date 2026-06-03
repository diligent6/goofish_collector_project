"""Playwright + 代理 + 控制台监控"""
import time
import requests as plain_requests
from playwright.sync_api import sync_playwright

print("[1/2] 获取代理...")
r = plain_requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json", "area": "330000",
    "protocol": 1, "mode": 2, "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_server = f"http://{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

print("[2/2] Playwright + 代理 + 控制台...")
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, proxy={
        "server": proxy_server,
        "username": info["account"],
        "password": info["password"],
    })
    context = browser.new_context()
    page = context.new_page()

    # 控制台监控
    page.on("console", lambda msg: print(f"     [console:{msg.type}] {msg.text[:150]}"))
    page.on("pageerror", lambda err: print(f"     [PAGE ERROR] {err}"))

    # 网络监控 - 只看 h5api
    def on_req(req):
        if "h5api" in req.url or "mtop.taobao" in req.url:
            print(f"     [REQ] {req.method} {req.url[:120]}")
    def on_resp(resp):
        if "h5api" in resp.url or "mtop.taobao" in resp.url:
            print(f"     [RESP] {resp.status} {resp.url[:120]}")
    def on_fail(req):
        if "h5api" in req.url or "mtop.taobao" in req.url:
            print(f"     [FAIL] {req.failure}")

    page.on("request", on_req)
    page.on("response", on_resp)
    page.on("requestfailed", on_fail)

    print("     访问首页(networkidle, 60s)...")
    try:
        page.goto("https://www.goofish.com/", timeout=60000, wait_until="networkidle")
        print("     networkidle!")
    except Exception as e:
        print(f"     goto异常: {str(e)[:100]}")

    time.sleep(5)
    cookies = {c["name"]: c["value"] for c in context.cookies()}
    m_h5_tk = cookies.get("_m_h5_tk", "")
    x5sec = cookies.get("x5sec", "")
    print(f"\n     cookies: {len(cookies)}个, _m_h5_tk={'✅' if m_h5_tk else '❌'}, x5sec={'✅' if x5sec else '❌'}")

    browser.close()
