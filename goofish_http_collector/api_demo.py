"""
闲鱼 H5 商品详情接口 —— 接口抽象 & 二次请求验证

接口定义
--------
POST https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/

Query Params:
  jsv          = "2.7.2"           # mtop JS 版本
  appKey       = "34839810"        # 闲鱼 H5 应用密钥（固定）
  t            = <13位UTC毫秒时间戳>
  sign         = MD5(token&t&appKey&data)
  v            = "1.0"
  type         = "originaljson"
  accountSite  = "xianyu"
  dataType     = "json"
  timeout      = "20000"
  api          = "mtop.taobao.idle.pc.detail"
  sessionOption= "AutoLoginOnly"

Body (form-urlencoded):
  data = '{"itemId":"<商品ID>"}'   # 紧凑 JSON，无空格

签名算法:
  token = _m_h5_tk 中 "_" 前的 32 位字符串
  sign  = MD5(token & t & appKey & data)

Cookie 分层:
  ├─ 基础 cookie: cna, isg, cookie2, tfstk, _tb_token_ 等（浏览器指纹）
  ├─ 会话 cookie: _m_h5_tk, _m_h5_tk_enc（约 2h / 24h 有效）
  └─ 风控 cookie: x5sec（安全验证通过后下发）

二次请求流程:
  [请求1] 带基础 cookie + 无效 sign → Set-Cookie 得 _m_h5_tk
  [请求2] 带完整 cookie + 正确 sign → 返回商品详情 JSON
"""

import hashlib
import json
import time
import requests

# ── 常量 ──────────────────────────────────────
APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"
BASE_HEADERS = {
    "accept": "application/json",
    "accept-language": "zh-CN,zh;q=0.9",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "referer": "https://www.goofish.com/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
}

# 种子 cookie（浏览器指纹级，不含 _m_h5_tk/_m_h5_tk_enc/x5sec）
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
}


def utc_ms() -> str:
    return str(int(time.time() * 1000))


def sign(token: str, t: str, data: dict) -> str:
    data_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    raw = f"{token}&{t}&{APP_KEY}&{data_str}"
    return hashlib.md5(raw.encode()).hexdigest()


def extract_cookie_from_setcookie(set_cookie_header: str, name: str) -> str | None:
    """从 Set-Cookie 头解析指定 cookie 值"""
    for part in set_cookie_header.replace(", ", ",").split(","):
        if f"{name}=" in part:
            return part.split(f"{name}=")[1].split(";")[0]
    return None


def build_params(t: str, s: str) -> dict:
    return {
        "jsv": "2.7.2",
        "appKey": APP_KEY,
        "t": t,
        "sign": s,
        "v": "1.0",
        "type": "originaljson",
        "accountSite": "xianyu",
        "dataType": "json",
        "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail",
        "sessionOption": "AutoLoginOnly",
    }


def fetch_item(item_id: str) -> dict | None:
    s = requests.Session()
    s.headers.update(BASE_HEADERS)
    for k, v in SEED_COOKIES.items():
        s.cookies.set(k, v, domain=".goofish.com")

    data_dict = {"itemId": item_id}
    data_str = json.dumps(data_dict, separators=(",", ":"), ensure_ascii=False)

    # ── 请求1：探路，拿 _m_h5_tk ──────────────
    t1 = utc_ms()
    params1 = build_params(t1, "0" * 32)  # 无效 sign
    body1 = {"data": data_str}

    print("[1/2] 探路请求（无 _m_h5_tk，无效 sign）...")
    r1 = s.post(API_URL, params=params1, data=body1)
    print(f"      status={r1.status_code}")

    set_cookie = r1.headers.get("Set-Cookie", "")
    m_h5_tk = extract_cookie_from_setcookie(set_cookie, "_m_h5_tk")
    m_h5_tk_enc = extract_cookie_from_setcookie(set_cookie, "_m_h5_tk_enc")

    # fallback: 从 session cookies 取
    if not m_h5_tk:
        m_h5_tk = s.cookies.get("_m_h5_tk")
    if not m_h5_tk_enc:
        m_h5_tk_enc = s.cookies.get("_m_h5_tk_enc")

    print(f"      _m_h5_tk={m_h5_tk}")
    print(f"      _m_h5_tk_enc={m_h5_tk_enc}")
    print(f"      Set-Cookie(前200): {set_cookie[:200]}")

    if not m_h5_tk:
        print("[!] 未获取到 _m_h5_tk")
        return None

    # 更新 cookie
    s.cookies.set("_m_h5_tk", m_h5_tk, domain=".goofish.com")
    if m_h5_tk_enc:
        s.cookies.set("_m_h5_tk_enc", m_h5_tk_enc, domain=".goofish.com")

    # ── 请求2：正式请求，动态签名 ──────────────
    token = m_h5_tk.split("_")[0]
    t2 = utc_ms()
    s2 = sign(token, t2, data_dict)
    params2 = build_params(t2, s2)

    print(f"[2/2] 正式请求（token={token[:8]}..., sign={s2}）...")
    r2 = s.post(API_URL, params=params2, data=body1)
    print(f"      status={r2.status_code}")

    result = r2.json()
    ret = result.get("ret", [])
    ret_code = ret[0] if ret else "UNKNOWN"

    if ret_code.startswith("SUCCESS"):
        item = result.get("data", {}).get("itemDO", {})
        print(f"      ✅ 成功!")
        print(f"      标题: {item.get('title', 'N/A')}")
        print(f"      价格: ¥{item.get('soldPrice', 'N/A')}")
        print(f"      状态: {item.get('itemStatusStr', 'N/A')}")
        return result
    else:
        print(f"      ❌ mtop 返回: {ret[:3]}...")
        print(f"      响应前300字: {r2.text[:300]}")
        return None


if __name__ == "__main__":
    fetch_item("1011869458356")
