"""AC-US-OPS-09.1 — اسکلت ماژول‌ها دقیقاً همان هشت جزء TD §۲ باشد.

چرا این تست: مرز ماژول‌ها فقط با قرارداد ابزار تضمین نمی‌شود؛ اگر کسی ماژول نهم بسازد یا
زیرلایه‌ای را جابه‌جا کند، migration/test مستقل هر ماژول بی‌سر و صدا می‌شکند.
"""

from __future__ import annotations

import importlib
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"

EXPECTED_MODULES = {
    "shared_kernel",
    "identity",
    "access",
    "knowledge",
    "coding_rules",
    "audit",
    "idempotency",
    "mcp_gateway",
    "api",
}

BUSINESS_MODULES = {
    "identity",
    "access",
    "knowledge",
    "coding_rules",
    "audit",
    "idempotency",
}

EXPECTED_LAYERS = {"domain", "application", "adapters"}


def test_exactly_the_documented_modules_exist() -> None:
    actual = {path.name for path in APP_ROOT.iterdir() if (path / "__init__.py").exists()}
    assert actual == EXPECTED_MODULES


def test_every_module_is_importable() -> None:
    for module_name in sorted(EXPECTED_MODULES):
        module = importlib.import_module(f"app.{module_name}")
        assert module.__doc__, f"{module_name} باید مسئولیت خودش را مستند کند"


def test_business_modules_have_three_layers() -> None:
    for module_name in sorted(BUSINESS_MODULES):
        for layer in sorted(EXPECTED_LAYERS):
            layer_init = APP_ROOT / module_name / layer / "__init__.py"
            assert layer_init.exists(), f"{module_name}/{layer} بدون __init__.py است"
