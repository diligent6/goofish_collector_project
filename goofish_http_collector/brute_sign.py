import hashlib

token = '931242d86855c9ea696499589bd0c7ff'
t = '1780311484704'
appKey = '34839810'
expected = 'efdb1dd44ad2121da7872c03fdbf473c'

candidates = [
    '{"itemId":"1011869458356"}',
    '{"itemNumId":"1011869458356"}',
    '{"itemNumId":"1011869458356","from":"pc"}',
    '{"itemNumId":1011869458356}',
    '{"itemId":"1011869458356","from":"pc"}',
    '%7B%22itemId%22%3A%221011869458356%22%7D',
    'data={"itemId":"1011869458356"}',
    '{"itemId":"1011869458356"}&spm_cnt=a21ybx.item.0.0',
    # Maybe the sign includes t itself?
]

for data in candidates:
    sign_str = f"{token}&{t}&{appKey}&{data}"
    computed = hashlib.md5(sign_str.encode()).hexdigest()
    match = "✅" if computed == expected else "  "
    print(f"{match} data={data[:60]}")
    print(f"   sign_str[:80]: {sign_str[:80]}")
    print(f"   computed: {computed}")

# Also try: maybe the sign is over the full form body with URL encoding
# content-length was 45, let's figure out the exact body
body_candidates = [
    'data=%7B%22itemId%22%3A%221011869458356%22%7D',
    'data=%7B%22itemNumId%22%3A%221011869458356%22%7D',
]
print("\n--- full body as data ---")
for body in body_candidates:
    sign_str = f"{token}&{t}&{appKey}&{body}"
    computed = hashlib.md5(sign_str.encode()).hexdigest()
    match = "✅" if computed == expected else "  "
    print(f"{match} body={body}")
    print(f"   computed: {computed}  len={len(body)}")
