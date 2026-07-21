from .. import config
from .base import FundDataSource
from .yfinance_source import YFinanceSource

_instance: FundDataSource = None


def get_data_source() -> FundDataSource:
    global _instance
    if _instance is not None:
        return _instance

    if config.DATA_SOURCE == "yfinance":
        _instance = YFinanceSource()
    elif config.DATA_SOURCE == "schwab":
        from .schwab_source import SchwabSource
        _instance = SchwabSource(config.SCHWAB_API_KEY, config.SCHWAB_API_SECRET)
    else:
        raise ValueError(f"Unknown DATA_SOURCE: {config.DATA_SOURCE}")

    return _instance
