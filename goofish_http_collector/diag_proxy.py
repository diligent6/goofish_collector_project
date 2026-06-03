"""Playwright 原生 + 代理 + 网络监控 → 诊断 API 调用"""
import json, time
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

print("[2/2] Playwright + 代理（监控网络）...")
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, proxy={
        "server": proxy_server,
        "username": info["account"],
        "password": info["password"],
    })
    context = browser.new_context()
    page = context.new_page()

    # 网络监控
    api_requests = []
    api_errors = []

    def on_request(req):
        if "h5api" in req.url or "mtop" in req.url:
            api_requests.append({"url": req.url[:120], "method": req.method, "time": time.time()})

    def on_response(resp):
        if "h5api" in resp.url or "mtop" in resp.url:
            print(f"     API响应: {resp.status} {resp.url[:100]}")

    def on_failed(req):
        if "h5api" in req.url or "mtop" in req.url:
            api_errors.append({"url": req.url[:120], "error": req.failure})
            print(f"     API失败: {req.failure} {req.url[:100]}")

    page.on("request", on_request)
    page.on("response", on_response)
    page.on("requestfailed", on_failed)

    # 访问首页
    print("     访问 goofish.com ...")
    try:
        page.goto("https://www.goofish.com/", timeout=60000, wait_until="domcontentloaded")
        print("     DOM 加载完成")
    except Exception as e:
        print(f"     加载异常: {str(e)[:80]}")

    # 等待网络请求完成
    print("     等待 API 调用(20s)...")
    time.sleep(20)

    # 再检查
    cookies = context.cookies()
    names = [c["name"] for c in cookies]
    m_h5_tk = next((c["value"] for c in cookies if c["name"] == "_m_h5_tk"), None)
    x5sec = next((c["value"] for c in cookies if c["name"] == "x5sec"), None)

    print(f"\n     结果: {len(cookies)} cookies")
    print(f"     _m_h5_tk: {'✅' if m_h5_tk else '❌'}")
    print(f"     x5sec: {'✅' if x5sec else '❌'}")
    print(f"     API请求数: {len(api_requests)}")
    print(f"     API失败数: {len(api_errors)}")
    for e in api_errors[:5]:
        print(f"       ❌ {e['error']}")

    browser.close()
