from __future__ import annotations

import sys
from pathlib import Path


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


# 打包后 exe 所在目录就是运行根目录：data/、config.json、VERSION、web_dist 都放在这里，
# 用户可以直接看到并备份。源码运行时则是仓库根目录。
BASE_DIR = (
    Path(sys.executable).resolve().parent
    if _is_frozen()
    else Path(__file__).resolve().parents[1]
)

# PyInstaller 解包出来的只读资源目录，仅在 --add-data 打包时才有值。
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))


def _resolve_asset(name: str) -> Path:
    external = BASE_DIR / name
    if external.exists():
        return external
    bundled = BUNDLE_DIR / name
    if bundled.exists():
        return bundled
    return external


def resolve_asset_dir(name: str) -> Path:
    """优先使用 exe 旁边的资源目录，方便用户替换；否则退回打包内置目录。"""
    return _resolve_asset(name)


def resolve_asset_file(name: str) -> Path:
    """同 resolve_asset_dir，但用于单个资源文件。"""
    return _resolve_asset(name)
