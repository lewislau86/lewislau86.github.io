"""Replay a bounded close-signal tape through NautilusTrader, never executing strategy text."""
from datetime import date
from decimal import Decimal
from nautilus_trader import __version__
from nautilus_trader.backtest.engine import BacktestEngine
from nautilus_trader.backtest.models import FeeModel
from nautilus_trader.config import BacktestEngineConfig, LoggingConfig
from nautilus_trader.model.currencies import USD
from nautilus_trader.model.data import QuoteTick
from nautilus_trader.model.enums import AccountType, OmsType, OrderSide
from nautilus_trader.model.identifiers import InstrumentId, Symbol
from nautilus_trader.model.instruments import Equity
from nautilus_trader.model.objects import Money, Price, Quantity
from nautilus_trader.trading.strategy import Strategy


def cents(amount):
    return int(amount.as_decimal() * 100)


class Commission(FeeModel):
    def __init__(self, rate):
        super().__init__()
        self.rate = rate

    def get_commission(self, order, fill_qty, fill_px, instrument):
        amount = cents(fill_px) * int(fill_qty)
        return Money(Decimal((amount * self.rate + 5000) // 10000) / 100, USD)


class Replay(Strategy):
    def __init__(self, iid, signals, exposure, fee):
        super().__init__()
        self.iid = iid
        self.signals = signals
        self.exposure = exposure
        self.fee = fee
        self.day = -1
        self.holdings = 0
        self.fills = []
        self.equity = []
        self.balance = 10000000

    def on_start(self):
        self.subscribe_quote_ticks(self.iid)

    def on_quote_tick(self, tick):
        if tick.ts_init % 86400000000000:
            self.balance = cents(self.portfolio.account(self.iid.venue).balance_total(USD))
            self.equity.append(self.balance + self.holdings * cents(tick.bid_price))
            return
        self.day += 1
        if not self.day:
            return
        action = self.signals[self.day - 1]
        if action > 0 and not self.holdings:
            side = OrderSide.BUY
            budget = self.balance * self.exposure // 100
            size = budget * 10000 // (cents(tick.ask_price) * (10000 + self.fee))
        elif action < 0 and self.holdings:
            side, size = OrderSide.SELL, self.holdings
        else:
            return
        if size:
            self.submit_order(self.order_factory.market(self.iid, side, Quantity.from_int(size)))

    def on_order_filled(self, event):
        buy = event.order_side == OrderSide.BUY
        self.holdings += int(event.last_qty) * (1 if buy else -1)
        self.fills.append([self.day, "buy" if buy else "sell", int(event.last_qty),
                           cents(event.last_px), cents(event.commission)])


def replay(bars, signals, fee, slip, exposure):
    if __version__ != "1.231.0":
        raise RuntimeError("需要 nautilus_trader==1.231.0")
    iid = InstrumentId.from_str("LAB.SIM")
    engine = BacktestEngine(BacktestEngineConfig(logging=LoggingConfig(bypass_logging=True), run_analysis=False))
    try:
        engine.add_venue(venue=iid.venue, oms_type=OmsType.NETTING, account_type=AccountType.CASH,
                         base_currency=USD, starting_balances=[Money(100000, USD)], fee_model=Commission(fee))
        engine.add_instrument(Equity(iid, Symbol("LAB"), USD, 2, Price.from_str("0.01"), Quantity.from_int(1), 0, 0))
        ticks = []
        depth = Quantity.from_int(1000000000000)
        for bar in bars:
            start = (date.fromisoformat(bar["date"]) - date(1970, 1, 1)).days * 86400000000000
            op, close = bar["open"], bar["close"]
            delta = (op * slip + 5000) // 10000
            for ns, bid, ask in [(start, op - delta, op + delta), (start + 86399000000000, close, close)]:
                ticks.append(QuoteTick(iid, Price(bid / 100, 2), Price(ask / 100, 2), depth, depth, ns, ns))
        engine.add_data(ticks)
        strat = Replay(iid, signals, exposure, fee)
        engine.add_strategy(strat)
        engine.run()
        result = engine.get_result()
        if len(strat.equity) != len(bars) or result.total_orders != len(strat.fills):
            raise ValueError("原生引擎未完全成交或缺少日线，请检查余额与数量限制")
        return dict(version=__version__, iterations=result.iterations, orders=strat.fills,
                    equity=strat.equity, cash=strat.balance, qty=strat.holdings)
    finally:
        engine.dispose()
