import pytest
from pydantic import ValidationError

from guwenguanzhi.config import Settings


def test_trading_is_rejected() -> None:
    with pytest.raises(ValidationError, match="Trading is not implemented"):
        Settings(trading_enabled=True)


def test_demo_is_default_provider() -> None:
    assert Settings(_env_file=None).data_provider == "demo"
