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
    "isg": "BDU14aips-bLnNdawLOAtGMWRLHvsunErGCEH7das6z7jlWAfwYdlESN3FK4zgF8",
    "cookie2": "1328fa1735172da96cc038ed5598d566",
    "_samesite_flag_": "true",
    "_tb_token_": "57963316e8b57",
    "mtop_partitioned_detect": "1",
    "_m_h5_tk": "931242d86855c9ea696499589bd0c7ff_1780316724220",
    "_m_h5_tk_enc": "03746d8c7593b31d1532891c23a2a8f0",
    "xlly_s": "1",
    "x5sec": "7b22733b32223a2233666265646630613833353433623239222c22617365727665723b33223a22307c434f6a563964414745497a573236662b2f2f2f2f2f77456144444d774d5451774e6a63334d6a45374d6a4371716432612b502f2f2f2f3842227d",
    "tfstk": "gXlKBlDMLhxHgGd6D6viE87zu4Ti9d0e-DufZuqhFcntlqS3FXVn2Tnnz02WYWc-XD0jKJc-z_USP08UqeJi82PzNnx0wI0E8gme2WxgNUg_ZzQ98mhK82PP7uicSfueeRm6MuNSV5Z_zzF5FywWWPauf6a5Ozs6Wzr_NMN7d56_lyQCA0NWWVZaP7aIV8Tt5lz7NuGvLwElRuC-Q15Lj5x4k_1S6yeBI2Z1NPlTJJEjRXC5NtzLpogQfHHkxgysz8hPz_ejRxozlDsB2ult5XMjchX3AxU-oY3BO1NnT2MbFjtPFmFK2-GQBa1L15rL6PGXrtri6kmS9RTcM8Vsi-NIId-3EWUxVXody_ijSqcUQbKAfuk3u5a-aE6828sPNjcAsjs0DzXBWFBPUJaaqu_fzd6R0waTmFXGUTyg7PEDWFBPUJaaWoYGITWzIP5.."
}
url = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.item.web.recommend.list/1.0/"
params = {
    "jsv": "2.7.2",
    "appKey": "34839810",
    "t": "1780313244068",
    "sign": "504e6d9c17fbcfc17f81f26d7368ea6e",
    "v": "1.0",
    "type": "originaljson",
    "accountSite": "xianyu",
    "dataType": "json",
    "timeout": "20000",
    "api": "mtop.taobao.idle.item.web.recommend.list",
    "sessionOption": "AutoLoginOnly",
    "spm_cnt": "a21ybx.item.0.0",
    "spm_pre": "a21ybx.home.feedsCnxh.3.4c053da6AKyqxs",
    "log_id": "4c053da6AKyqxs"
}
data = {
    "data": "{\"itemId\":1039897815953,\"categoryId\":\"126912096\",\"pageNum\":1,\"pageSize\":30,\"reqFrom\":\"xianyuweb\"}"
}
response = requests.post(url, headers=headers, cookies=cookies, params=params, data=data)

print(response.text[:600])
print(response)
