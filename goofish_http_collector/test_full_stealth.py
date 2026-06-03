"""全栈风控：浏览器(代理)拿cookie → 浏览器内JS直接调API（最佳伪装）"""
import json, time, requests
from scrapling.fetchers import StealthySession

# ── 1. 获取代理 ──────────────────────────────
print("[1/3] 获取代理...")
r = requests.get("https://api.jikip.com/ip-get", params={
    "num": 1, "minute": 30, "format": "json",
    "area": "330000", "protocol": 1, "mode": 2,
    "key": "3h5akmnjip58t",
}, timeout=15)
info = r.json()["data"]["list"][0]
proxy_server = f"http://{info['ip']}:{info['port']}"
print(f"     {info['ip']}:{info['port']} ({info['net']})")

# ── 2. 浏览器过代理 ──────────────────────────
print("[2/3] 浏览器(代理)访问首页...")
with StealthySession(
    headless=True,
    proxy={
        "server": proxy_server,
        "username": info["account"],
        "password": info["password"],
    },
) as bs:
    # 访问首页让 JS 完成所有验证
    bs.fetch("https://www.goofish.com/")
    time.sleep(3)

    # 访问商品详情页，触发 API 调用和 x5sec 计算
    bs.fetch("https://www.goofish.com/item?id=1039897815953")
    time.sleep(5)  # 等 API 调用完成、x5sec 写入

    # 获取最终 cookie
    page = bs.fetch("https://www.goofish.com/")
    cookies = {c["name"]: c["value"] for c in page.cookies}
    m_h5_tk = cookies.get("_m_h5_tk", "")
    token = m_h5_tk.split("_")[0] if m_h5_tk else ""

    print(f"     {len(cookies)} cookies, token={token[:16] if token else '❌'}")
    for k in ["_m_h5_tk", "x5sec", "isg", "tfstk", "cna", "cookie2"]:
        v = cookies.get(k)
        print(f"       {'✅' if v else '❌'} {k}: {str(v)[:40] if v else '-'}")

    if not token:
        print("[!] 失败")
        exit(1)

    # ── 3. 浏览器内通过 JS fetch 调 API ──────
    print("[3/3] 浏览器内 JS fetch 调 API...")
    import hashlib
    APP_KEY = "34839810"
    data_str = '{"itemId":"1039897815953"}'
    t = str(int(time.time() * 1000))
    sign = hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

    # 通过浏览器页面执行 JS fetch
    api_url = (
        f"https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/?"
        f"jsv=2.7.2&appKey={APP_KEY}&t={t}&sign={sign}&v=1.0"
        f"&type=originaljson&accountSite=xianyu&dataType=json&timeout=20000"
        f"&api=mtop.taobao.idle.pc.detail&sessionOption=AutoLoginOnly"
    )

    # 在浏览器页面中用 JS 发 fetch 请求
    page_obj = bs.page_pool[0] if hasattr(bs, 'page_pool') else None
    if page_obj is None:
        # 获取当前页面
        page_obj = bs.fetch("about:blank")

    # 用 Playwright page.evaluate 执行 fetch
    js_code = f"""
    async () => {{
        const resp = await fetch("{api_url}", {{
            method: "POST",
            headers: {{
                "accept": "application/json",
                "content-type": "application/x-www-form-urlencoded",
                "origin": "https://www.goofish.com",
                "referer": "https://www.goofish.com/",
            }},
            body: "data={data_str}",
            credentials: "include",
        }});
        const text = await resp.text();
        return text;
    }}
    """

    try:
        # 获取底层 Playwright page
        pw_page = bs.page_pool[0] if hasattr(bs, 'page_pool') and bs.page_pool else None
        if pw_page is None:
            # 尝试通过 context 获取
            pw_page = bs.context.pages[0] if hasattr(bs, 'context') else None

        if pw_page:
            result_text = pw_page.evaluate(js_code)
            print(f"     响应长度: {len(result_text)}")
            result = json.loads(result_text)
            ret_code = result.get("ret", [])[0] if result.get("ret") else ""
            print(f"     ret: {ret_code}")

            if "SUCCESS" in str(ret_code):
                item = result.get("data", {}).get("itemDO", {})
                print(f"\n🎉🎉🎉 通了！")
                print(f"   标题: {item.get('title', '?')[:50]}")
                print(f"   价格: ¥{item.get('soldPrice')}  {item.get('itemStatusStr')}")
            else:
                print(f"     body: {result_text[:300]}")
        else:
            print("[!] 无法获取 Playwright page 对象")
    except Exception as e:
        print(f"[!] JS fetch 失败: {e}")
