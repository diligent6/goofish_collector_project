import hashlib

# 从新请求提取
token = '931242d86855c9ea696499589bd0c7ff'
t = '1780311484704'
appKey = '34839810'
data = '{"itemId":"1011869458356"}'
expected_sign = 'efdb1dd44ad2121da7872c03fdbf473c'

sign_str = f"{token}&{t}&{appKey}&{data}"
computed = hashlib.md5(sign_str.encode()).hexdigest()

print(f"sign_str:  {sign_str}")
print(f"computed:  {computed}")
print(f"expected:  {expected_sign}")
print(f"match:     {computed == expected_sign}")
