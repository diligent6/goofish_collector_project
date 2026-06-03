"""
Excel 输入读取模块。

从运营提供的 Excel 中读取「店铺链接」列，供 main.py 逐条采集。
依赖 pandas + openpyxl（见 requirements.txt）。

列名必须与 config.yaml 中 input.link_column 一致（区分大小写）。
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


class ExcelShopReader:
    """
    Excel 店铺链接读取器。

    Args:
        excel_path: Excel 文件绝对路径。
        link_column: 表头列名，存放 goofish 店铺 personal URL。
        sheet_name: 工作表名；为 None 时 pandas 使用第一个 sheet（索引 0）。
    """

    def __init__(self, excel_path: Path, link_column: str, sheet_name: str | None = None):
        self.excel_path = excel_path
        self.link_column = link_column
        # pandas：sheet_name=0 表示第一个工作表
        self.sheet_name = sheet_name or 0

    def load_shop_urls(self) -> list[str]:
        """
        读取店铺 URL 列，去空、去首尾空白。

        Returns:
            非空店铺链接列表，顺序与 Excel 行顺序一致。

        Raises:
            FileNotFoundError: Excel 文件不存在。
            ValueError: 找不到 link_column 对应列。
        """
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel 文件不存在: {self.excel_path}")

        df = pd.read_excel(self.excel_path, sheet_name=self.sheet_name)

        if self.link_column not in df.columns:
            raise ValueError(
                f"Excel 中未找到列: {self.link_column}，当前列为: {list(df.columns)}"
            )

        # dropna → 转 str → strip → 过滤空字符串
        shop_urls = (
            df[self.link_column]
            .dropna()
            .astype(str)
            .str.strip()
            .loc[lambda series: series != ""]
            .tolist()
        )

        return shop_urls
