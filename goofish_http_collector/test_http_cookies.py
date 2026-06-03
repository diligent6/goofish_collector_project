"""纯 HTTP 请求访问 goofish 首页，看能拿到哪些 cookie"""
from scrapling.fetchers import FetcherSession

with FetcherSession(impersonate="chrome") as s:
    r = s.get("https://www.goofish.com/")
    
    print(f"status: {r.status}")
    print(f"\n── Set-Cookie 头 ──")
    for k, v in r.headers.items():
        if "cookie" in k.lower():
            print(f"  {k}: {v[:300]}")

    print(f"\n── 响应中带了多少 cookie ──")
    # Scrapling 的响应可能没有直接暴露 jar，用 headers 反查
    set_cookie_headers = r.headers.get("Set-Cookie", "")
    count = set_cookie_headers.count("; ") + 1 if set_cookie_headers else 0
    print(f"  估算: {count} 个")
    
    # 列出 cookie 名称
    for part in set_cookie_headers.replace(", ", ",").split(","):
        if "=" in part:
            name = part.split("=")[0].strip()
            print(f"  - {name}")
    
    print(f"\n── 关键 cookie 检查 ──")
    for key in ["_m_h5_tk", "cna", "isg", "cookie2", "x5sec", "tfstk"]:
        found = key in set_cookie_headers
        print(f"  {'✅' if found else '❌'} {key}")
