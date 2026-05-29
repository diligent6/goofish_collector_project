# Goofish Frontend 测试运行脚本 (Windows PowerShell)

Write-Host "═══════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  Goofish Frontend 测试运行脚本" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

$TestType = if ($args[0]) { $args[0] } else { "all" }
$ReportType = if ($args[1]) { $args[1] } else { "verbose" }

switch ($TestType) {
    "unit" {
        Write-Host "运行单元测试..." -ForegroundColor Yellow
        npx vitest run --reporter=$ReportType "src/**/*.test.js"
    }
    "integration" {
        Write-Host "运行集成测试..." -ForegroundColor Yellow
        npx vitest run --reporter=$ReportType "src/tests/integration.test.js"
    }
    "coverage" {
        Write-Host "运行测试并生成覆盖率报告..." -ForegroundColor Yellow
        npx vitest run --coverage
        Write-Host "覆盖率报告已生成在 coverage/ 目录" -ForegroundColor Green
    }
    "ui" {
        Write-Host "启动可视化测试界面..." -ForegroundColor Yellow
        npx vitest --ui
    }
    "watch" {
        Write-Host "启动监听模式..." -ForegroundColor Yellow
        npx vitest
    }
    "api" {
        Write-Host "运行 API 测试..." -ForegroundColor Yellow
        npx vitest run --reporter=$ReportType "src/api/api.test.js"
    }
    "stores" {
        Write-Host "运行 Store 测试..." -ForegroundColor Yellow
        npx vitest run --reporter=$ReportType "src/stores/*.test.js"
    }
    "components" {
        Write-Host "运行组件测试..." -ForegroundColor Yellow
        npx vitest run --reporter=$ReportType "src/components/*.test.js"
    }
    "all" {
        Write-Host "运行所有测试..." -ForegroundColor Yellow
        npx vitest run --reporter=$ReportType
    }
    default {
        Write-Host "运行所有测试..." -ForegroundColor Yellow
        npx vitest run --reporter=$ReportType
    }
}

Write-Host ""
Write-Host "═══════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "测试完成！" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════" -ForegroundColor Cyan
