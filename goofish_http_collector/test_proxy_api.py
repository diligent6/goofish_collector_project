"""测试代理 API 是否可用"""
import requests

url = "https://api.jikip.com/ip-get"
params = {
    "num": 1,
    "minute": 1,
    "format": "json",
    "area": "all",
    "protocol": 1,
    "mode": 2,
    "key": "3h5akmnjip58t",
}

r = requests.get(url, params=params, timeout=15)
print(f"status: {r.status_code}")
print(f"response:\n{r.text}")
