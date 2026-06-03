"""
配置加载模块。

职责：
    - 读取 config.yaml（所有可调参数集中在此文件）
    - 支持环境变量替换（格式: ${ENV_VAR}）
    - 将相对路径解析为基于项目根目录的绝对路径
    - 通过 AppConfig 属性访问 browser / input / collector / output / runtime 各段

使用示例：
    app_config = ConfigManager.load("config.yaml")
    timeout = app_config.browser.get("timeout_ms", 30000)
    excel = app_config.resolve_path(app_config.input["excel_path"])
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


def _resolve_env_vars(value: str) -> str:
    """
    解析字符串中的环境变量引用。

    格式：${ENV_VAR} 或 ${ENV_VAR:default}

    Args:
        value: 可能包含环境变量引用的字符串。

    Returns:
        替换后的字符串。
    """
    if not isinstance(value, str):
        return value

    def replace_match(match):
        var_name = match.group(1)
        default = match.group(2)
        return os.environ.get(var_name, default if default is not None else "")

    # 匹配 ${VAR} 或 ${VAR:default}
    pattern = r"\$\{(\w+)(?::(.+?))?\}"
    return re.sub(pattern, replace_match, value)


def _resolve_dict_env_vars(data: Any) -> Any:
    """递归解析字典中的环境变量。"""
    if isinstance(data, dict):
        return {k: _resolve_dict_env_vars(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [_resolve_dict_env_vars(item) for item in data]
    elif isinstance(data, str):
        return _resolve_env_vars(data)
    else:
        return data


@dataclass
class AppConfig:
    """
    应用配置对象。

    Attributes:
        raw: YAML 解析后的完整字典。
        project_root: config.yaml 所在目录，作为相对路径的基准。
    """

    raw: dict[str, Any]
    project_root: Path

    @property
    def browser(self) -> dict[str, Any]:
        """Playwright 启动参数：headless、timeout、user_data_dir 等。"""
        return self.raw.get("browser", {})

    @property
    def input(self) -> dict[str, Any]:
        """Excel 输入：excel_path、sheet_name、link_column。"""
        return self.raw.get("input", {})

    @property
    def collector(self) -> dict[str, Any]:
        """采集行为：在售筛选、滚动、详情间隔、重试等。"""
        return self.raw.get("collector", {})

    @property
    def output(self) -> dict[str, Any]:
        """输出：json_path、schema_version。"""
        return self.raw.get("output", {})

    @property
    def runtime(self) -> dict[str, Any]:
        """运行控制：save_every_shop、continue_when_failed 等。"""
        return self.raw.get("runtime", {})

    @property
    def proxy(self) -> dict[str, Any]:
        """代理 IP 配置：enabled、proxy_list、max_use_per_ip 等。"""
        return self.raw.get("proxy", {})

    def resolve_path(self, path_value: str) -> Path:
        """
        将配置中的相对路径解析为绝对路径。

        绝对路径原样返回；相对路径相对于 project_root（config.yaml 所在目录）。

        Args:
            path_value: 配置文件中的路径字符串。

        Returns:
            解析后的 Path 对象。
        """
        path = Path(path_value)
        return path if path.is_absolute() else self.project_root / path


class ConfigManager:
    """从 YAML 文件加载并构造 AppConfig。"""

    @staticmethod
    def load(config_path: str = "config/config.yaml") -> AppConfig:
        """
        加载 YAML 配置文件。

        Args:
            config_path: 配置文件路径，默认为项目根下的 config.yaml。

        Returns:
            填充好的 AppConfig 实例。
        """
        config_file = Path(config_path).resolve()
        project_root = config_file.parent

        with config_file.open("r", encoding="utf-8") as file:
            raw_config = yaml.safe_load(file) or {}

        # 解析环境变量
        raw_config = _resolve_dict_env_vars(raw_config)

        return AppConfig(raw=raw_config, project_root=project_root)
