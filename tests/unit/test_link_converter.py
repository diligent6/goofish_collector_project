"""LinkConverter 单元测试"""

import pytest
from goofish_http_collector.utils import LinkConverter


class TestLinkConverter:
    """LinkConverter 测试类"""

    def test_extract_shop_id_from_seller_id_param(self):
        """测试从 sellerId 参数提取店铺ID"""
        url = "https://2.taobao.com/item.htm?id=123&sellerId=456"
        assert LinkConverter.extract_shop_id(url) == "456"

    def test_extract_shop_id_from_user_id_param(self):
        """测试从 user_id 参数提取店铺ID"""
        url = "https://shop.m.taobao.com/shop/shop_index.htm?user_id=789"
        assert LinkConverter.extract_shop_id(url) == "789"

    def test_extract_shop_id_from_empty_url(self):
        """测试空链接"""
        assert LinkConverter.extract_shop_id("") is None
        assert LinkConverter.extract_shop_id(None) is None

    def test_extract_shop_id_from_invalid_url(self):
        """测试无效链接"""
        url = "https://example.com/page"
        assert LinkConverter.extract_shop_id(url) is None

    def test_extract_item_id_from_item_id_param(self):
        """测试从 itemId 参数提取商品ID"""
        url = "https://market.m.taobao.com/app/idleFish-F2e/widle-taobao-rax/page-detail?itemId=123456"
        assert LinkConverter.extract_item_id(url) == "123456"

    def test_extract_item_id_from_id_param(self):
        """测试从 id 参数提取商品ID"""
        url = "https://market.m.taobao.com/app/idleFish-F2e/widle-taobao-rax/page-detail?id=789012"
        assert LinkConverter.extract_item_id(url) == "789012"

    def test_extract_item_id_from_empty_url(self):
        """测试空链接"""
        assert LinkConverter.extract_item_id("") is None
        assert LinkConverter.extract_item_id(None) is None

    def test_detect_shop_link_type(self):
        """测试检测店铺链接类型"""
        url1 = "https://shop.m.taobao.com/shop/shop_index.htm?user_id=123"
        url2 = "https://2.taobao.com/item.htm?sellerId=456"
        assert LinkConverter.detect_link_type(url1) == LinkConverter.TYPE_SHOP
        assert LinkConverter.detect_link_type(url2) == LinkConverter.TYPE_SHOP

    def test_detect_item_link_type(self):
        """测试检测商品链接类型"""
        url1 = "https://market.m.taobao.com/app/idleFish-F2e/widle-taobao-rax/page-detail?itemId=123"
        url2 = "https://item.taobao.com/item.htm?id=456"
        url3 = "https://www.goofish.com/item?id=789"
        url4 = "https://h5.m.goofish.com/item?id=101"
        assert LinkConverter.detect_link_type(url1) == LinkConverter.TYPE_ITEM
        assert LinkConverter.detect_link_type(url2) == LinkConverter.TYPE_ITEM
        assert LinkConverter.detect_link_type(url3) == LinkConverter.TYPE_ITEM
        assert LinkConverter.detect_link_type(url4) == LinkConverter.TYPE_ITEM

    def test_detect_unknown_link_type(self):
        """测试检测未知链接类型"""
        url = "https://example.com/page"
        assert LinkConverter.detect_link_type(url) == LinkConverter.TYPE_UNKNOWN
        assert LinkConverter.detect_link_type("") == LinkConverter.TYPE_UNKNOWN
        assert LinkConverter.detect_link_type(None) == LinkConverter.TYPE_UNKNOWN

    def test_to_shop_link(self):
        """测试转换为标准店铺链接"""
        url1 = "https://2.taobao.com/item.htm?id=123&sellerId=456"
        url2 = "https://shop.m.taobao.com/shop/shop_index.htm?user_id=789&other=param"

        expected1 = "https://shop.m.taobao.com/shop/shop_index.htm?user_id=456"
        expected2 = "https://shop.m.taobao.com/shop/shop_index.htm?user_id=789"

        assert LinkConverter.to_shop_link(url1) == expected1
        assert LinkConverter.to_shop_link(url2) == expected2

    def test_to_shop_link_invalid(self):
        """测试无效链接转换为店铺链接"""
        url = "https://example.com/page"
        assert LinkConverter.to_shop_link(url) is None

    def test_to_item_link(self):
        """测试转换为标准商品链接"""
        url1 = "https://market.m.taobao.com/app/idleFish-F2e/widle-taobao-rax/page-detail?itemId=123456&other=param"
        url2 = "https://item.taobao.com/item.htm?id=789012"

        expected1 = "https://www.goofish.com/item?id=123456"
        expected2 = "https://www.goofish.com/item?id=789012"

        assert LinkConverter.to_item_link(url1) == expected1
        assert LinkConverter.to_item_link(url2) == expected2

    def test_to_item_link_invalid(self):
        """测试无效链接转换为商品链接"""
        url = "https://example.com/page"
        assert LinkConverter.to_item_link(url) is None

    def test_normalize_shop_link(self):
        """测试标准化店铺链接"""
        url = "https://2.taobao.com/item.htm?sellerId=456"
        expected = "https://shop.m.taobao.com/shop/shop_index.htm?user_id=456"
        assert LinkConverter.normalize(url) == expected

    def test_normalize_item_link(self):
        """测试标准化商品链接"""
        url = "https://item.taobao.com/item.htm?id=789012"
        expected = "https://www.goofish.com/item?id=789012"
        assert LinkConverter.normalize(url) == expected

    def test_normalize_goofish_item_link(self):
        """测试标准化 goofish.com/item 格式的商品链接"""
        url1 = "https://www.goofish.com/item?id=1051868095404"
        url2 = "https://h5.m.goofish.com/item?id=1051868095404&spm=test&ut_sk=xxx"
        expected = "https://www.goofish.com/item?id=1051868095404"
        assert LinkConverter.normalize(url1) == expected
        assert LinkConverter.normalize(url2) == expected

    def test_normalize_unknown_link(self):
        """测试标准化未知链接"""
        url = "https://example.com/page"
        assert LinkConverter.normalize(url) is None

    def test_is_valid_shop_link(self):
        """测试验证店铺链接"""
        valid_url = "https://shop.m.taobao.com/shop/shop_index.htm?user_id=123"
        invalid_url = "https://example.com/page"

        assert LinkConverter.is_valid_shop_link(valid_url) is True
        assert LinkConverter.is_valid_shop_link(invalid_url) is False

    def test_is_valid_item_link(self):
        """测试验证商品链接"""
        valid_url = "https://market.m.taobao.com/app/idleFish-F2e/widle-taobao-rax/page-detail?itemId=123"
        invalid_url = "https://example.com/page"

        assert LinkConverter.is_valid_item_link(valid_url) is True
        assert LinkConverter.is_valid_item_link(invalid_url) is False

    def test_real_world_shop_link(self):
        """测试真实世界的店铺链接"""
        url = "https://2.taobao.com/item.htm?id=793988978185&sellerId=2211063928817&ut_sk=1.ZCN%2BPqJXKlsDAKRXvKWLKqWN_21646297_1735645337.Copy.detail.793988978185.2211063928817&sourceType=item&suid=8E5E0E0C-5C5E-4C1C-8C5E-0E0C5E5E0C5E&shareUniqueId=31234567890&un=abcdef123456&share_crt_v=1&un_site=0&spm=a2159r.13376460.0.0&sp_abtk=gray_1_code_simpleonline&tbSocialPopKey=shareItem&sp_tk=token123&cpp=1&shareurl=true&short_name=h.g1234567&bxsign=sign123&sm=abc123&app=chrome"

        shop_id = LinkConverter.extract_shop_id(url)
        assert shop_id == "2211063928817"

        shop_link = LinkConverter.to_shop_link(url)
        assert shop_link == "https://shop.m.taobao.com/shop/shop_index.htm?user_id=2211063928817"

        assert LinkConverter.is_valid_shop_link(url) is True
        assert LinkConverter.detect_link_type(url) == LinkConverter.TYPE_SHOP
