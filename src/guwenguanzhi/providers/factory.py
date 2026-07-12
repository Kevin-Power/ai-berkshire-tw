from guwenguanzhi.config import Settings
from guwenguanzhi.providers.base import MarketDataProvider
from guwenguanzhi.providers.composite import CompositeMarketDataProvider
from guwenguanzhi.providers.demo import DemoMarketDataProvider
from guwenguanzhi.providers.security_status import (
    DemoSecurityStatusProvider,
    OfficialSecurityStatusProvider,
)
from guwenguanzhi.providers.tpex import TpexMarketDataProvider
from guwenguanzhi.providers.twse import TwseMarketDataProvider


def build_provider(settings: Settings) -> MarketDataProvider:
    twse = TwseMarketDataProvider(
        timeout_seconds=settings.http_timeout_seconds,
        user_agent=settings.http_user_agent,
    )
    if settings.data_provider == "twse":
        return twse
    if settings.data_provider == "official":
        return CompositeMarketDataProvider(
            twse,
            TpexMarketDataProvider(
                timeout_seconds=settings.http_timeout_seconds,
                user_agent=settings.http_user_agent,
            ),
        )
    return DemoMarketDataProvider()


def build_status_provider(
    settings: Settings,
) -> DemoSecurityStatusProvider | OfficialSecurityStatusProvider:
    if settings.data_provider == "demo":
        return DemoSecurityStatusProvider()
    return OfficialSecurityStatusProvider(
        timeout_seconds=settings.http_timeout_seconds,
        user_agent=settings.http_user_agent,
    )
