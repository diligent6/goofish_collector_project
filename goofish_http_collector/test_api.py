import requests


headers = {
    "accept": "application/json",
    "accept-language": "zh-CN,zh;q=0.9",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "priority": "u=1, i",
    "referer": "https://www.goofish.com/",
    "sec-ch-ua": "\"Not:A-Brand\";v=\"99\", \"Google Chrome\";v=\"145\", \"Chromium\";v=\"145\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
}
cookies = {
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
    "_m_h5_tk": "931242d86855c9ea696499589bd0c7ff_1780316724220",
    "_m_h5_tk_enc": "03746d8c7593b31d1532891c23a2a8f0",
    "x5sec": "7b22733b32223a2265313565366531376238333133393262222c22617365727665723b33223a22307c4349322f396441474550362f6d3651444767777a4d4445304d4459334e7a49784f7a457771716e646d766a2f2f2f2f2f41513d3d227d"
}
url = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"
params = {
    "jsv": "2.7.2",
    "appKey": "34839810",
    "t": "1780309880787",
    "sign": "3970a100a38fe77cd94e45fa18948ac8",
    "v": "1.0",
    "type": "originaljson",
    "accountSite": "xianyu",
    "dataType": "json",
    "timeout": "20000",
    "api": "mtop.taobao.idle.pc.detail",
    "sessionOption": "AutoLoginOnly",
    "spm_cnt": "a21ybx.item.0.0",
    "spm_pre": "a21ybx.home.feedsCnxh.3.4c053da6Qh6qrC",
    "log_id": "4c053da6Qh6qrC"
}
data = {
    "data": "{\"itemId\":\"1011869458356\"}"
}
response = requests.post(url, headers=headers, cookies=cookies, params=params, data=data)

print(response.text)
print(response)
