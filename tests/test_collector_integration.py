"""
采集模块集成测试
测试 Worker 和采集流程是否能正常工作
"""
import sys
import os
from pathlib import Path

# 设置 UTF-8 编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加路径
_BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
_PROJECT_ROOT = _BACKEND_DIR.parent
_COLLECTOR_DIR = _PROJECT_ROOT / "goofish_collector"

sys.path.insert(0, str(_BACKEND_DIR))
sys.path.insert(0, str(_PROJECT_ROOT))
sys.path.insert(0, str(_COLLECTOR_DIR))

def test_imports():
    """测试所有必要的导入是否正常"""
    print("测试 1: 检查导入...")

    try:
        # 测试 backend 导入
        from database import SessionLocal, startup_init
        from dao.collect_task_dao import CollectTaskDAO
        from dao.shop_link_dao import ShopLinkDAO
        from dao.item_link_dao import ItemLinkDAO
        print("  ✓ Backend 模块导入成功")
    except Exception as e:
        print(f"  ✗ Backend 模块导入失败: {e}")
        return False

    try:
        # 测试 collector 导入
        from goofish_collector.pipeline import run_full, run_items_only
        from goofish_collector.collector.engine import GoofishCollector
        from goofish_collector.config import ConfigManager
        print("  ✓ Collector 模块导入成功")
    except Exception as e:
        print(f"  ✗ Collector 模块导入失败: {e}")
        return False

    try:
        # 测试 utils 导入
        from goofish_collector.utils import dismiss_goofish_popups
        print("  ✓ Utils 模块导入成功")
    except Exception as e:
        print(f"  ✗ Utils 模块导入失败: {e}")
        return False

    return True


def test_database_connection():
    """测试数据库连接"""
    print("\n测试 2: 检查数据库连接...")

    try:
        from database import SessionLocal

        # 测试连接（不调用 startup_init，因为它会尝试导入 utils.init_admin）
        session = SessionLocal()
        try:
            from models.collect_task import CollectTask
            count = session.query(CollectTask).count()
            print(f"  ✓ 数据库连接成功 (任务数: {count})")
            return True
        finally:
            session.close()
    except Exception as e:
        print(f"  ✗ 数据库连接失败: {e}")
        return False


def test_config_loading():
    """测试配置文件加载"""
    print("\n测试 3: 检查配置文件...")

    try:
        from goofish_collector.config import ConfigManager

        config_path = _COLLECTOR_DIR / "config" / "config.yaml"
        if not config_path.exists():
            print(f"  ✗ 配置文件不存在: {config_path}")
            return False

        cfg = ConfigManager.load(str(config_path))
        print(f"  ✓ 配置文件加载成功")
        print(f"    - Browser headless: {cfg.browser.get('headless', False)}")
        print(f"    - Proxy enabled: {cfg.proxy.get('enabled', False)}")
        return True
    except Exception as e:
        print(f"  ✗ 配置文件加载失败: {e}")
        return False


def test_worker_functions():
    """测试 Worker 核心函数"""
    print("\n测试 4: 检查 Worker 函数...")

    try:
        import worker

        # 测试路径设置
        assert worker._BACKEND_DIR.exists(), "Backend 目录不存在"
        assert worker._PROJECT_ROOT.exists(), "项目根目录不存在"
        assert worker._COLLECTOR_DIR.exists(), "Collector 目录不存在"
        print("  ✓ Worker 路径配置正确")

        # 测试辅助函数
        now = worker._now()
        assert now, "时间函数失败"
        print(f"  ✓ Worker 辅助函数正常 (now: {now})")

        return True
    except Exception as e:
        print(f"  ✗ Worker 函数测试失败: {e}")
        return False


def test_shop_link_operations():
    """测试店铺链接操作"""
    print("\n测试 5: 检查店铺链接操作...")

    try:
        from database import SessionLocal
        from dao.shop_link_dao import ShopLinkDAO

        session = SessionLocal()
        try:
            # 查询店铺链接
            links = ShopLinkDAO.get_all(session)
            print(f"  ✓ 店铺链接查询成功 (数量: {len(links)})")

            if links:
                link = links[0]
                print(f"    - 示例链接: {link.url[:50]}...")
                print(f"    - 状态: {link.last_status}")

            return True
        finally:
            session.close()
    except Exception as e:
        print(f"  ✗ 店铺链接操作失败: {e}")
        return False


def test_collect_task_operations():
    """测试采集任务操作"""
    print("\n测试 6: 检查采集任务操作...")

    try:
        from database import SessionLocal
        from dao.collect_task_dao import CollectTaskDAO

        session = SessionLocal()
        try:
            # 查询任务
            tasks = CollectTaskDAO.get_all(session)
            print(f"  ✓ 采集任务查询成功 (总数: {len(tasks)})")

            # 统计各状态任务数
            queued = [t for t in tasks if t.status == "queued"]
            running = [t for t in tasks if t.status == "running"]
            completed = [t for t in tasks if t.status == "completed"]
            failed = [t for t in tasks if t.status == "failed"]

            print(f"    - 排队中: {len(queued)}")
            print(f"    - 运行中: {len(running)}")
            print(f"    - 已完成: {len(completed)}")
            print(f"    - 失败: {len(failed)}")

            return True
        finally:
            session.close()
    except Exception as e:
        print(f"  ✗ 采集任务操作失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("采集模块集成测试")
    print("=" * 60)

    results = []

    # 运行测试
    results.append(("导入测试", test_imports()))
    results.append(("数据库连接", test_database_connection()))
    results.append(("配置加载", test_config_loading()))
    results.append(("Worker 函数", test_worker_functions()))
    results.append(("店铺链接操作", test_shop_link_operations()))
    results.append(("采集任务操作", test_collect_task_operations()))

    # 汇总结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name:20s} {status}")

    print("-" * 60)
    print(f"总计: {passed}/{total} 通过")

    if passed == total:
        print("\n🎉 所有测试通过！采集模块可以正常工作。")
        return 0
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败，需要修复。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
