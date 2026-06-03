"""直接用之前拿到的 token，跳过探路，验证是否能拉数据"""
import hashlib, json, time, requests

TOKEN = "ebf538a719200d886e5ad20507300657"  # 第二次成功拿到的
APP_KEY = "34839810"
API_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idle.pc.detail/1.0/"

s = requests.Session()
s.headers.update({
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
    "accept": "application/json",
    "accept-language": "zh-CN,zh;q=0.9",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "referer": "https://www.goofish.com/",
})

# 完整 cookie（含之前拿到的 _m_h5_tk）
cookies = {
    "cna": "29WCIkP63jACATFdQU7g03K9",
    "isg": "BDU14aips-bLnNdawLOAtGMWRLHvsunErGCEH7das6z7jlWAfwYdlESN3FK4zgF8",
    "cookie2": "1328fa1735172da96cc038ed5598d566",
    "_tb_token_": "57963316e8b57",
    "_m_h5_tk": f"{TOKEN}_1780321841168",
    "_m_h5_tk_enc": "14079d5c27f56223dbde26b487443ce9",
    "x5sec": "7b22733b32223a2265313565366531376238333133393262222c22617365727665723b33223a22307c4349322f396441474550362f6d3651444767777a4d4445304d4459334e7a49784f7a457771716e646d766a2f2f2f2f2f41513d3d227d",
}
for k, v in cookies.items():
    s.cookies.set(k, v, domain=".goofish.com")

# 测试两个商品
for item_id in ["1011869458356", "1048754241238"]:
    data_dict = {"itemId": item_id}
    data_str = json.dumps(data_dict, separators=(",", ":"))
    t = str(int(time.time() * 1000))
    sign = hashlib.md5(f"{TOKEN}&{t}&{APP_KEY}&{data_str}".encode()).hexdigest()

    params = {
        "jsv": "2.7.2", "appKey": APP_KEY, "t": t, "sign": sign,
        "v": "1.0", "type": "originaljson", "accountSite": "xianyu",
        "dataType": "json", "timeout": "20000",
        "api": "mtop.taobao.idle.pc.detail", "sessionOption": "AutoLoginOnly",
    }
    data = {"data": data_str}

    r = s.post(API_URL, params=params, data=data)
    result = r.json()
    ret = result.get("ret", [])
    ret_code = ret[0] if ret else ""

    if ret_code.startswith("SUCCESS"):
        item = result.get("data", {}).get("itemDO", {})
        print(f"✅ {item_id}: {item.get('title','?')[:40]}  ¥{item.get('soldPrice','?')}")
    else:
        print(f"❌ {item_id}: {ret_code}")
