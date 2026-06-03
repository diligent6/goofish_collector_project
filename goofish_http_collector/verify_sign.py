import hashlib

token = '931242d86855c9ea696499589bd0c7ff'
t = '1780309880787'
appKey = '34839810'
data = '{"itemId":"1011869458356"}'
expected_sign = '3970a100a38fe77cd94e45fa18948ac8'

sign_str = token + '&' + t + '&' + appKey + '&' + data
computed = hashlib.md5(sign_str.encode()).hexdigest()

print(f'sign string: {sign_str}')
print(f'computed:     {computed}')
print(f'expected:     {expected_sign}')
print(f'match: {computed == expected_sign}')
