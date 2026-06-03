from scrapling.fetchers import FetcherSession

COOKIE_STRING = "cna=29WCIkP63jACATFdQU7g03K9; t=4532c56c3abb4551b66a64a64c2a7f9f; tracknick=tb281733035; sgcookie=E100gMj7uJwDJ2COWV%2BC1EfXQxo7KPO2Nb%2FX7LYwqLpZK%2FcEyE5zUnBgjuYi%2FYfww44v%2Bpyqk5XOX%2F2rPsnAhp8M%2FZVmyvaWYIa5Cygd%2FanovbdIspqmonpUr%2BsBd3jGhi8B; isg=BDU14aips-bLnNdawLOAtGMWRLHvsunErGCEH7das6z7jlWAfwYdlESN3FK4zgF8; cookie2=1328fa1735172da96cc038ed5598d566; _samesite_flag_=true; _tb_token_=57963316e8b57; mtop_partitioned_detect=1; _m_h5_tk=931242d86855c9ea696499589bd0c7ff_1780316724220; _m_h5_tk_enc=03746d8c7593b31d1532891c23a2a8f0; xlly_s=1; x5sec=7b22733b32223a2233666265646630613833353433623239222c22617365727665723b33223a22307c434f6a563964414745497a573236662b2f2f2f2f2f77456144444d774d5451774e6a63334d6a45374d6a4371716432612b502f2f2f2f3842227d; tfstk=gOGmIf90sxybe6SytGPXECUpy_JRcSN_UcCTX5EwUur5DiCx7Gmi4D3AMf3ajcm8VqC9lqQjFD3FMjpb61Vb15-pvBdKkqN__j9gidEjz4awyrWkhFsb15-p25lK3MNsDK2YI-uyrPU_bPoa7_rzVy54_oyN4TzU4lPZb-rz4rac0lz4b88u5ura_5oaaU4g4lPa_curMBp4cflraH9fpqvYn5huo-qEop1NsbfLnku4q1-EZrA_Yqrl_1qF6aQ-rqKcO4Fj_D4KDQ5mxVuIQ8cG4HqsZ4lqQ4sDzW0oevemEn5g2jUgL5yl71uu_xytgWRFqzMrkAljmNfaljhLIkwk71wTaXeELmb6R4P47cwI6H1b0VuIOvFHiMamU2Vl4rBPLwcP1z8taO6_3zauvhKeDir1s1IMrUXe5-z7lkLkrO6_3zauvUYlLFw4PrZd."

with FetcherSession(impersonate="chrome") as session:
    r = session.post(
        "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/",
        params={
            "jsv": "2.7.2", "appKey": "34839810", "t": "1780313361761",
            "sign": "ea6bae87d0d92f7c4e90873398d9ac5e", "v": "1.0",
            "type": "originaljson", "accountSite": "xianyu",
            "dataType": "json", "timeout": "20000",
            "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
        },
        headers={
            "accept": "application/json",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://www.goofish.com",
            "referer": "https://www.goofish.com/",
            "cookie": COOKIE_STRING,
        },
        data={"data": '{"itemId":"1039897815953"}'},
    )

    print(f"status: {r.status}")
    result = r.json()
    ret = result.get("ret", [])
    ret_code = ret[0] if ret else ""
    print(f"ret: {ret_code}")

    if "SUCCESS" in str(ret_code):
        item = result.get("data", {}).get("itemDO", {})
        print(f"✅ {item.get('title', '?')[:50]}")
        print(f"   ¥{item.get('soldPrice', '?')}  {item.get('itemStatusStr', '?')}")
        print(f"   想要:{item.get('wantCnt')} 浏览:{item.get('browseCnt')}")
    else:
        print(f"body前300: {r.text[:300]}")
