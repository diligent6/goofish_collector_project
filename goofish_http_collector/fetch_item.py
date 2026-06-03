import hashlib
import time
import requests

# ── 基础配置 ──────────────────────────────────
APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"
BASE_HEADERS = {
    "accept": "application/json",
    "accept-language": "zh-CN,zh;q=0.9",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "referer": "https://www.goofish.com/",
    "sec-ch-ua": '"Not:A-Brand";v="99", "Google Chrome";v="145", "Chromium";v="145"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
}

# 种子 cookie（从浏览器抓取，不含 _m_h5_tk / _m_h5_tk_enc / x5sec）
SEED_COOKIES = {
    "cna": "29WCIkP63jACATFdQU7g03K9",
    "t": "4532c56c3abb4551b66a64a64c2a7f9f",
    "tracknick": "tb281733035",
    "sgcookie": "E100gMj7uJwDJ2COWV%2BC1EfXQxo7KPO2Nb%2FX7LYwqLpZK%2FcEyE5zUnBgjuYi%2FYfww44v%2Bpyqk5XOX%2F2rPsnAhp8M%2FZVmyvaWYIa5Cygd%2FanovbdIspqmonpUr%2BsBd3jGhi8B",
    "tfstk": "gmjIHTXaKXcQ6KyLwXyZh_TziS-7QRrqFY9RnTnEeHKKwbBv_6ReY8qWw6ANYBWevQn5aTSFag6oVLBRZJAzKPWhK3x8gS-709Xhxq-T4MiJWcBMF4n87eh4PHzTgSr4byH9VWNVLlrQwFpk6ppJepesWLJJ2pd-JRO9FK0-9_K8CR9Wd2p-J2EtXKJ22QCJ2R69sLKJp_K8COdMejL81d4B99woXNr4WyWhpCi-2MEkRItjz0mlfpTC2_R6FLs6deOvPqRmCMCNeMSHSygpqO7fNaCY_2RdlK16uwNjAs1HeT9ROoDX6M65febZ92pXABTAvEE7nOTR5GtFv70cQOOplh7aSW8yA6_DieUgs_66T_IBWXNwaZWNvF1Y_c1kPaIeXMFTcgkj0I_JZ4M6o096gRwsr4xDdtd7093J9epMQiy_CXgkJdv6gRwsr4YpIdS4CRGIr",
    "isg": "BDU14aips-bLnNdawLOAtGMWRLHvsunErGCEH7das6z7jlWAfwYdlESN3FK4zgF8",
    "cookie2": "1328fa1735172da96cc038ed5598d566",
    "_samesite_flag_": "true",
    "_tb_token_": "57963316e8b57",
    "mtop_partitioned_detect": "1",
    "x5sec": "7b22733b32223a2265313565366531376238333133393262222c22617365727665723b33223a22307c4349322f396441474550362f6d3651444767777a4d4445304d4459334e7a49784f7a457771716e646d766a2f2f2f2f2f41513d3d227d",
}


def get_utc_timestamp() -> str:
    return str(int(time.time() * 1000))


def parse_token(m_h5_tk: str) -> str:
    """从 _m_h5_tk 中提取 token（下划线前的部分）"""
    return m_h5_tk.split("_")[0]


def compute_sign(token: str, t: str, app_key: str, data: str) -> str:
    """MD5(token&t&appKey&data)"""
    sign_str = f"{token}&{t}&{app_key}&{data}"
    return hashlib.md5(sign_str.encode()).hexdigest()


def fetch_item(item_id: str) -> dict:
    """
    二次请求法获取闲鱼商品详情：
    1. 带种子 cookie → 首次 API 请求 → Set-Cookie 拿 _m_h5_tk
    2. 解析 token → 计算 sign → 二次 API 请求 → 拿数据
    """
    session = requests.Session()
    session.headers.update(BASE_HEADERS)

    # 注入种子 cookie
    for name, value in SEED_COOKIES.items():
        session.cookies.set(name, value, domain=".goofish.com")

    # ── 第一步：获取 _m_h5_tk ──────────────────
    t1 = get_utc_timestamp()
    data_str = f'{{"itemId":"{item_id}"}}'
    params1 = {
        "jsv": "2.7.2",
        "appKey": APP_KEY,
        "t": t1,
        "sign": "0",
        "v": "1.0",
        "type": "originaljson",
        "accountSite": "xianyu",
        "dataType": "json",
        "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail",
        "sessionOption": "AutoLoginOnly",
    }
    data = {"data": data_str}

    print("[1/2] 首次请求（获取 _m_h5_tk）...")
    resp1 = session.post(API_URL, params=params1, data=data)

    set_cookie = resp1.headers.get("Set-Cookie", "")
    print(f"      status: {resp1.status_code}")
    print(f"      Set-Cookie: {set_cookie[:200]}...")

    # 从 Set-Cookie 提取 _m_h5_tk
    m_h5_tk = None
    m_h5_tk_enc = None
    for item in set_cookie.replace(", ", ",").split(","):
        if "_m_h5_tk=" in item:
            m_h5_tk = item.split("_m_h5_tk=")[1].split(";")[0]
        if "_m_h5_tk_enc=" in item:
            m_h5_tk_enc = item.split("_m_h5_tk_enc=")[1].split(";")[0]

    # 也尝试从 session cookies 获取
    if not m_h5_tk:
        m_h5_tk = session.cookies.get("_m_h5_tk", domain=".goofish.com")
    if not m_h5_tk_enc:
        m_h5_tk_enc = session.cookies.get("_m_h5_tk_enc", domain=".goofish.com")

    print(f"      _m_h5_tk: {m_h5_tk}")
    print(f"      _m_h5_tk_enc: {m_h5_tk_enc}")

    if not m_h5_tk:
        raise RuntimeError("无法获取 _m_h5_tk，种子 cookie 可能已过期")

    # 更新 session cookie
    session.cookies.set("_m_h5_tk", m_h5_tk, domain=".goofish.com")
    if m_h5_tk_enc:
        session.cookies.set("_m_h5_tk_enc", m_h5_tk_enc, domain=".goofish.com")

    # ── 第二步：计算 sign → 获取数据 ──────────
    token = parse_token(m_h5_tk)
    t2 = get_utc_timestamp()
    sign = compute_sign(token, t2, APP_KEY, data_str)

    params2 = {
        "jsv": "2.7.2",
        "appKey": APP_KEY,
        "t": t2,
        "sign": sign,
        "v": "1.0",
        "type": "originaljson",
        "accountSite": "xianyu",
        "dataType": "json",
        "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail",
        "sessionOption": "AutoLoginOnly",
    }

    print(f"[2/2] 二次请求（token={token[:16]}... sign={sign}）...")
    resp2 = session.post(API_URL, params=params2, data=data)

    result = resp2.json()

    ret = result.get("ret", [])
    if isinstance(ret, list) and len(ret) > 0:
        ret_code = ret[0]
        if ret_code != "SUCCESS":
            print(f"[!] mtop 返回错误: {ret}")
            print(f"     完整响应: {resp2.text[:500]}")
            return result

    print(f"      ✅ 成功获取数据")
    return result


if __name__ == "__main__":
    item_id = "1011869458356"
    result = fetch_item(item_id)

    item_data = result.get("data", {}).get("itemDO", {})
    print("\n" + "=" * 50)
    print(f"标题:   {item_data.get('title')}")
    print(f"价格:   ¥{item_data.get('soldPrice')}")
    print(f"状态:   {item_data.get('itemStatusStr')}")
    print(f"想要:   {item_data.get('wantCnt')}")
    print(f"浏览:   {item_data.get('browseCnt')}")
    print(f"图片数: {len(item_data.get('imageInfos', []))}")
    print(f"标签:   {[t.get('text') for t in item_data.get('commonTags', [])]}")
    print(f"SKU数:  {len(item_data.get('skuList', []))}")
    print("=" * 50)
