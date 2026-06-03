"""完整种子 cookie 获取：首页 + 详情页 → 触发 x5sec"""
import json, time
from scrapling.fetchers import StealthySession

print("[*] 启动无头浏览器...")
t0 = time.time()

with StealthySession(headless=True) as s:
    print(f"[*] 就绪 ({time.time() - t0:.1f}s)")

    # 步骤1: 访问首页，获取基础 cookie + _m_h5_tk
    print("[1/3] 访问首页...")
    s.fetch("https://www.goofish.com/")

    # 步骤2: 访问商品详情页，触发 API 调用和 x5sec
    print("[2/3] 访问商品详情页（触发 API）...")
    s.fetch("https://www.goofish.com/item?id=1039897815953")

    # 步骤3: 等一会让 JS 完成
    print("[3/3] 等待 JS 执行...")
    time.sleep(3)

    # 获取所有 cookie
    # 需要刷新 page 或从 session 底层获取
    page = s.fetch("https://www.goofish.com/")
    cookies = {}
    for c in page.cookies:
        name = c.get("name", "")
        value = c.get("value", "")
        if name:
            cookies[name] = value

    print(f"\n[*] 共 {len(cookies)} 个 cookie:")
    for key in ["_m_h5_tk", "_m_h5_tk_enc", "x5sec", "x5sectag", "isg", "cna", "cookie2", "tfstk", "xlly_s", "t", "_tb_token_"]:
        val = cookies.get(key)
        print(f"  {'✅' if val else '❌'} {key}: {str(val)[:50] if val else '-'}")

    # 保存
    cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
    with open("data/seed_cookies.txt", "w") as f:
        f.write(cookie_str)
    print(f"\n[*] 已保存 data/seed_cookies.txt")
