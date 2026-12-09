# 从全新 clone 构建 ALAS 离线改图工具

## 环境

- Windows 10/11
- Python 3.13
- PowerShell 5.1 或更高
- 可选：Node.js，用于自动修复旧存档

## 初始化

在仓库根目录执行：

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r tools\alas-offline\requirements.txt
```

## 测试

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tools\alas-offline\tests -p "test_*.py"
.\.venv\Scripts\python.exe -m unittest discover -s tools\war3map-injector\tests -p "test_*.py"
```

## 打包

```powershell
powershell -ExecutionPolicy Bypass -File tools\alas-offline\build_portable.ps1
```

默认输出目录：

```text
dist\ALAS-Offline
```

分发时必须保留整个 `ALAS-Offline` 文件夹，包括 `_internal`。可直接运行
`ALAS-Offline.exe`；`ALAS-Offline-CLI.exe --version` 可用于验证打包版本。

打包 spec 依赖仓库中的以下内容，缺少任意一项都会直接失败：

- `tools/alas-offline/requirements.txt`
- `maps/_wing_src/`
- `maps/port/lost_temple_30/LostTempleLV_BladeMaster30.w3x`
- `scripts/`、`synthesis/`、`heroes/`
- `tools/recover/` 中的存档修复工具
- `tools/_devos-map-doctor/` 与 `tools/war3map-injector/`
