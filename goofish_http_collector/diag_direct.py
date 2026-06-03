"""浏览器直连 + 网络监控：看 API 调用能否完成，能否拿到 x5sec"""
import time
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    context = browser.new_context()
    page = context.new_page()

    stats = {"ok": 0, "fail": 0}

    def on_resp(resp):
        if "h5api" in resp.url:
            stats["ok"] += 1
            print(f"  [API✅] {resp.status} {resp.url[:120]}")
    def on_fail(req):
        if "h5api" in req.url:
            stats["fail"] += 1
            print(f"  [API❌] {req.url[:120]}")

    page.on("response", on_resp)
    page.on("requestfailed", on_fail)

    print("访问首页(networkidle)...")
    try:
        page.goto("https://www.goofish.com/", wait_until="networkidle", timeout=90000)
        print("networkidle!")
    except:
        print("超时但继续")

    # 等 API 调用完成
    for i in range(6):
        time.sleep(5)
        cookies = {c["name"]: c["value"] for c in context.cookies()}
        keys = [k for k in cookies if k in ["_m_h5_tk", "x5sec", "x5sectag", "isg"]]
        print(f"  +{5*(i+1)}s: {len(cookies)} cookies, 关键={keys}")
        if "_m_h5_tk" in cookies and "x5sec" in cookies:
            print("  🎉 拿到 x5sec 了！")
            break

    cookies = {c["name"]: c["value"] for c in context.cookies()}
    print(f"\n总: {len(cookies)} cookies, API成功={stats['ok']}, API失败={stats['fail']}")
    for k in ["_m_h5_tk", "_m_h5_tk_enc", "x5sec", "x5sectag", "isg", "cna", "cookie2", "tfstk", "_tb_token_"]:
        print(f"  {'✅' if cookies.get(k) else '❌'} {k}")

    browser.close()
