"""采集模块单元测试：helpers URL 解析/构造、时间函数。"""
from goofish_collector.utils.helpers import (
    extract_query_param,
    extract_user_id,
    extract_item_id,
    build_shop_key,
    build_shop_identity,
    build_item_key,
    beijing_now_iso,
)


def test_extract_query_param():
    assert extract_query_param("http://x.com?a=1&b=2", "a") == "1"
    assert extract_query_param("http://x.com?a=1&b=2", "b") == "2"
    assert extract_query_param("http://x.com?a=1", "missing") == ""
    assert extract_query_param("http://x.com", "a") == ""


def test_extract_user_id():
    url = "https://www.goofish.com/personal?userId=12345&other=x"
    assert extract_user_id(url) == "12345"
    assert extract_user_id("http://x.com") == ""


def test_extract_item_id():
    url = "https://www.goofish.com/item?id=67890&other=x"
    assert extract_item_id(url) == "67890"


def test_build_shop_key():
    assert build_shop_key("12345") == "https://www.goofish.com/personal?userId=12345"


def test_build_shop_identity():
    assert build_shop_identity("12345") == "userId:12345"


def test_build_item_key():
    assert build_item_key("67890") == "https://www.goofish.com/item?id=67890"


def test_beijing_now_iso_format():
    """验证返回 ISO 格式，毫秒精度，+08:00 结尾。"""
    result = beijing_now_iso()
    assert "T" in result
    assert result.endswith("+08:00")
    assert "." in result  # 毫秒
