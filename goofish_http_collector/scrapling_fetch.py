"""Scrapling 版二次请求法 — 探路拿 _m_h5_tk → 动态签名取数据"""
import hashlib
import json
import time
from scrapling.fetchers import FetcherSession

APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"

# 种子 cookie（不含 _m_h5_tk / _m_h5_tk_enc / x5sec）
SEED_COOKIE = "cna=29WCIkP63jACATFdQU7g03K9; t=4532c56c3abb4551b66a64a64c2a7f9f; tracknick=tb281733035; sgcookie=E100gMj7uJwDJ2COWV%2BC1EfXQxo7KPO2Nb%2FX7LYwqLpZK%2FcEyE5zUnBgjuYi%2FYfww44v%2Bpyqk5XOX%2F2rPsnAhp8M%2FZVmyvaWYIa5Cygd%2FanovbdIspqmonpUr%2BsBd3jGhi8B; isg=BDU14aips-bLnNdawLOAtGMWRLHvsunErGCEH7das6z7jlWAfwYdlESN3FK4zgF8; cookie2=1328fa1735172da96cc038ed5598d566; _samesite_flag_=true; _tb_token_=57963316e8b57; mtop_partitioned_detect=1; xlly_s=1; x5sec=7b22733b32223a2233666265646630613833353433623239222c22617365727665723b33223a22307c434f6a563964414745497a573236662b2f2f2f2f2f77456144444d774d5451774e6a63334d6a45374d6a4371716432612b502f2f2f2f3842227d; tfstk=gOGmIf90sxybe6SytGPXECUpy_JRcSN_UcCTX5EwUur5DiCx7Gmi4D3AMf3ajcm8VqC9lqQjFD3FMjpb61Vb15-pvBdKkqN__j9gidEjz4awyrWkhFsb15-p25lK3MNsDK2YI-uyrPU_bPoa7_rzVy54_oyN4TzU4lPZb-rz4rac0lz4b88u5ura_5oaaU4g4lPa_curMBp4cflraH9fpqvYn5huo-qEop1NsbfLnku4q1-EZrA_Yqrl_1qF6aQ-rqKcO4Fj_D4KDQ5mxVuIQ8cG4HqsZ4lqQ4sDzW0oevemEn5g2jUgL5yl71uu_xytgWRFqzMrkAljmNfaljhLIkwk71wTaXeELmb6R4P47cwI6H1b0VuIOvFHiMamU2Vl4rBPLwcP1z8taO6_3zauvhKeDir1s1IMrUXe5-z7lkLkrO6_3zauvUYlLFw4PrZd."


def utc_ms() -> str:
    return str(int(time.time() * 1000))


def sign(token: str, t: str, data: dict) -> str:
    data_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return hashlib.md5(f"{token}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()


def make_params(t: str, s: str) -> dict:
    return {
        "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": s,
        "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
        "dataType": "json", "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
    }


def extract_cookie(set_cookie: str, name: str) -> str | None:
    for part in set_cookie.replace(", ", ",").split(","):
        if f"{name}=" in part:
            return part.split(f"{name}=")[1].split(";")[0]
    return None


def fetch_item(item_id: str):
    with FetcherSession(impersonate="chrome") as s:

        # ── 请求1：探路 ──────────────────────
        print("[1/2] 探路（无 _m_h5_tk，无效 sign）...")
        r1 = s.post(
            API_URL,
            params=make_params(utc_ms(), "0" * 32),
            headers={
                "accept": "application/json",
                "content-type": "application/x-www-form-urlencoded",
                "origin": "https://www.goofish.com",
                "referer": "https://www.goofish.com/",
                "cookie": SEED_COOKIE,
            },
            data={"data": '{"itemId":"' + item_id + '"}'},
        )

        # 检查 Set-Cookie
        set_cookie = r1.headers.get("Set-Cookie", r1.headers.get("set-cookie", ""))
        print(f"      Set-Cookie(前200): {set_cookie[:200]}")

        m_h5_tk = extract_cookie(set_cookie, "_m_h5_tk")
        m_h5_tk_enc = extract_cookie(set_cookie, "_m_h5_tk_enc")
        print(f"      _m_h5_tk: {m_h5_tk}")
        print(f"      _m_h5_tk_enc: {m_h5_tk_enc}")

        if not m_h5_tk:
            # 也检查下响应体
            print(f"      body前200: {r1.text[:200]}")
            print("[!] 探路失败：未获取到 _m_h5_tk")
            return None

        token = m_h5_tk.split("_")[0]

        # ── 请求2：动态签名取数据 ─────────────
        data_dict = {"itemId": item_id}
        t2 = utc_ms()
        s2 = sign(token, t2, data_dict)

        # 构造完整 cookie
        full_cookie = f"{SEED_COOKIE}; _m_h5_tk={m_h5_tk}"
        if m_h5_tk_enc:
            full_cookie += f"; _m_h5_tk_enc={m_h5_tk_enc}"

        print(f"[2/2] 正式请求（token={token[:8]}... sign={s2}）...")
        r2 = s.post(
            API_URL,
            params=make_params(t2, s2),
            headers={
                "accept": "application/json",
                "content-type": "application/x-www-form-urlencoded",
                "origin": "https://www.goofish.com",
                "referer": "https://www.goofish.com/",
                "cookie": full_cookie,
            },
            data={"data": json.dumps(data_dict, separators=(",", ":"))},
        )

        result = r2.json()
        ret = result.get("ret", [])
        ret_code = ret[0] if ret else ""

        if "SUCCESS" in str(ret_code):
            item = result.get("data", {}).get("itemDO", {})
            print(f"      ✅ {item.get('title', '?')[:40]}  ¥{item.get('soldPrice')}")
            return result
        else:
            print(f"      ❌ {ret_code}")
            print(f"      body前200: {r2.text[:200]}")
            return None


if __name__ == "__main__":
    fetch_item("1039897815953")
