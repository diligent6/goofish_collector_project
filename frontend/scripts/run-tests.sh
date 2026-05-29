#!/bin/bash

# Goofish Frontend 测试运行脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}═══════════════════════════════════════════${NC}"
echo -e "${BLUE}  Goofish Frontend 测试运行脚本${NC}"
echo -e "${BLUE}═══════════════════════════════════════════${NC}"
echo ""

# 解析命令行参数
TEST_TYPE="${1:-all}"
REPORT_TYPE="${2:-text}"

case $TEST_TYPE in
  "unit")
    echo -e "${YELLOW}运行单元测试...${NC}"
    npx vitest run --reporter=$REPORT_TYPE src/**/*.test.js
    ;;
  "integration")
    echo -e "${YELLOW}运行集成测试...${NC}"
    npx vitest run --reporter=$REPORT_TYPE src/tests/integration.test.js
    ;;
  "coverage")
    echo -e "${YELLOW}运行测试并生成覆盖率报告...${NC}"
    npx vitest run --coverage
    echo -e "${GREEN}覆盖率报告已生成在 coverage/ 目录${NC}"
    ;;
  "ui")
    echo -e "${YELLOW}启动可视化测试界面...${NC}"
    npx vitest --ui
    ;;
  "watch")
    echo -e "${YELLOW}启动监听模式...${NC}"
    npx vitest
    ;;
  "api")
    echo -e "${YELLOW}运行 API 测试...${NC}"
    npx vitest run --reporter=$REPORT_TYPE src/api/api.test.js
    ;;
  "stores")
    echo -e "${YELLOW}运行 Store 测试...${NC}"
    npx vitest run --reporter=$REPORT_TYPE src/stores/*.test.js
    ;;
  "components")
    echo -e "${YELLOW}运行组件测试...${NC}"
    npx vitest run --reporter=$REPORT_TYPE src/components/*.test.js
    ;;
  "all"|*)
    echo -e "${YELLOW}运行所有测试...${NC}"
    npx vitest run --reporter=$REPORT_TYPE
    ;;
esac

echo ""
echo -e "${BLUE}═══════════════════════════════════════════${NC}"
echo -e "${GREEN}测试完成！${NC}"
echo -e "${BLUE}═══════════════════════════════════════════${NC}"
