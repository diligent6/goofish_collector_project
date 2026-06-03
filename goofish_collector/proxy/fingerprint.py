"""
浏览器指纹伪装 — 降低自动化检测概率，延长单 IP 寿命。

阶段 2 能力：
    - 随机 User-Agent（从真实 Chrome 列表中抽取）
    - 随机窗口分辨率
    - 隐藏 webdriver 自动化标记
    - 固定中文时区，减少异常特征

用法：
    from browser_fingerprint import random_context_params, random_launch_args, init_fingerprint_hide

    # 在 browser.launch() 时
    browser = playwright.chromium.launch(args=random_launch_args())

    # 在 browser.new_context() 时
    context = browser.new_context(**random_context_params())

    # 在 page 创建后（隐藏 webdriver）
    init_fingerprint_hide(page)
"""

from __future__ import annotations

import random
from typing import Any

# ---------------------------------------------------------------------------
# User-Agent 池（Windows Chrome 真实 UA，定期更新）
# ---------------------------------------------------------------------------
_USER_AGENTS = [
    # Chrome 120-130 Windows 10/11
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    # Edge 等同 Chromium 内核
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 Edg/130.0.0.0",
]

# ---------------------------------------------------------------------------
# 窗口分辨率池（主流桌面尺寸）
# ---------------------------------------------------------------------------
_VIEWPORTS = [
    {"width": 1366, "height": 768},
    {"width": 1440, "height": 900},
    {"width": 1536, "height": 864},
    {"width": 1280, "height": 720},
    {"width": 1920, "height": 1080},
]


def random_user_agent() -> str:
    """随机返回一个真实 Chrome User-Agent。"""
    return random.choice(_USER_AGENTS)


def random_viewport() -> dict[str, int]:
    """随机返回一个窗口分辨率配置。"""
    return random.choice(_VIEWPORTS)


def random_launch_args() -> list[str]:
    """返回 Playwright browser.launch() 的 args 参数。

    主要目的是禁用自动化特征暴露。
    """
    return [
        "--disable-blink-features=AutomationControlled",
    ]


def random_context_params() -> dict[str, Any]:
    """返回 Playwright browser.new_context() 的参数。

    包含随机 UA、随机视口、中文语言/时区。
    """
    return {
        "user_agent": random_user_agent(),
        "viewport": random_viewport(),
        "locale": "zh-CN",
        "timezone_id": "Asia/Shanghai",
        # 不设 geolocation——闲鱼不需要浏览器定位
        # 写死反而可能和代理 IP 所在地不一致，暴露指纹
    }


# playwright-stealth 可选导入，未安装时降级为手写 JS
try:
    from playwright_stealth import Stealth as _Stealth
    _HAS_STEALTH = True
except ImportError:
    _HAS_STEALTH = False


# 可轮换的 GPU 配置池，覆盖主流桌面显卡
_GPU_PROFILES = [
    {"vendor": "Intel Inc.",              "renderer": "Intel Iris OpenGL Engine"},
    {"vendor": "Intel Inc.",              "renderer": "ANGLE (Intel, Intel(R) UHD Graphics Direct3D11 vs_5_0 ps_5_0)"},
    {"vendor": "NVIDIA Corporation",      "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0)"},
    {"vendor": "NVIDIA Corporation",      "renderer": "ANGLE (NVIDIA, NVIDIA GeForce GTX 1650 Direct3D11 vs_5_0 ps_5_0)"},
    {"vendor": "AMD",                     "renderer": "ANGLE (AMD, AMD Radeon(TM) Graphics Direct3D11 vs_5_0 ps_5_0)"},
    {"vendor": "Google Inc. (Intel)",     "renderer": "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0)"},
    {"vendor": "Google Inc. (NVIDIA)",    "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3070 Direct3D11 vs_5_0 ps_5_0)"},
]

# 可轮换的 CPU 核心数（覆盖轻薄本到工作站）
_CPU_CORES = [4, 6, 8, 12, 16]


def init_fingerprint_hide(page: Any, seed: int | None = None) -> None:
    """
    在页面加载前注入脚本，隐藏自动化特征并随机化硬件指纹。

    优先使用 playwright-stealth（覆盖 18+ 检测点），未安装时降级为手写 JS
    （覆盖 webdriver / plugins / languages / hardwareConcurrency / WebGL vendor）。

    Args:
        page: Playwright Page 对象。
        seed: 随机种子（可选）。相同 seed 产生相同硬件指纹，用于调试。
              留空则完全随机。
    """
    rng = random.Random(seed) if seed is not None else random

    gpu = rng.choice(_GPU_PROFILES)
    cores = rng.choice(_CPU_CORES)

    if _HAS_STEALTH:
        stealth = _Stealth(
            webgl_vendor_override=gpu["vendor"],
            webgl_renderer_override=gpu["renderer"],
            navigator_hardware_concurrency=cores,
            navigator_languages_override=("zh-CN", "zh"),
            navigator_platform_override="Win32",
            chrome_runtime=False,
        )
        stealth.apply_stealth_sync(page)
    else:
        # 降级：手写 JS 覆盖核心检测点
        page.add_init_script(
            f"""
            Object.defineProperty(navigator, 'webdriver', {{ get: () => false }});
            Object.defineProperty(navigator, 'plugins', {{ get: () => [1, 2, 3, 4, 5] }});
            Object.defineProperty(navigator, 'languages', {{ get: () => ['zh-CN', 'zh', 'en'] }});
            Object.defineProperty(navigator, 'hardwareConcurrency', {{ get: () => {cores} }});
            (() => {{
                const proto = WebGLRenderingContext.prototype;
                const getParam = proto.getParameter;
                proto.getParameter = function(p) {{
                    if (p === 37445) return '{gpu["vendor"]}';
                    if (p === 37446) return '{gpu["renderer"]}';
                    return getParam.apply(this, arguments);
                }};
            }})();
            """
        )
