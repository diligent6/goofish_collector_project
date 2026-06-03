"""链接解析工具路由 — 解析淘宝短链接为闲鱼商品链接。"""

from __future__ import annotations

import re
import urllib.request
import urllib.error
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/utils", tags=["utils"])


def _extract_goofish_url(html: str) -> str | None:
    """从淘宝短链接页面 HTML 中提取闲鱼商品 URL。"""
    # 查找 h5.m.goofish.com/item 的 URL
    match = re.search(r"https://h5\.m\.goofish\.com/item[^\"' ]+", html)
    if match:
        url = match.group(0)
        # 统一为标准格式
        item_match = re.search(r'itemId=(\d+)', url)
        if item_match:
            return f"https://www.goofish.com/item?id={item_match.group(1)}"
        return url

    # 兜底：直接找 itemId 数字
    match = re.search(r'itemId[=\\\'"]+(\d+)', html)
    if match:
        return f"https://www.goofish.com/item?id={match.group(1)}"

    return None


@router.get("/resolve-link")
def resolve_link(url: str = Query(..., description="需要解析的短链接")):
    """
    解析淘宝短链接，获取最终的闲鱼商品链接。
    """
    if not url or not url.strip():
        raise HTTPException(status_code=400, detail="url 不能为空")

    url = url.strip()

    # 如果已经是 goofish.com 链接，直接返回
    if "goofish.com" in url or "gofish.com" in url:
        item_id = None
        match = re.search(r'[?&](?:id|itemId)=(\d+)', url)
        if match:
            item_id = match.group(1)
        return {
            "success": True,
            "originalUrl": url,
            "resolvedUrl": url,
            "itemId": item_id,
            "source": "direct",
        }

    # 请求短链接页面，从 HTML 中提取商品信息
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        })
        resp = urllib.request.urlopen(req, timeout=15)
        html = resp.read().decode("utf-8", errors="replace")

        resolved_url = _extract_goofish_url(html)
        if not resolved_url:
            raise HTTPException(
                status_code=502,
                detail="无法从页面中提取闲鱼商品链接，请确认链接有效",
            )

        item_id = None
        match = re.search(r'id=(\d+)', resolved_url)
        if match:
            item_id = match.group(1)

        return {
            "success": True,
            "originalUrl": url,
            "resolvedUrl": resolved_url,
            "itemId": item_id,
            "source": "resolved",
        }

    except urllib.error.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"链接跳转失败: HTTP {e.code}")
    except urllib.error.URLError as e:
        raise HTTPException(status_code=502, detail=f"链接跳转失败: {e.reason}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"解析失败: {str(e)}")
