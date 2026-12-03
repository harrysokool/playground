from dataclasses import dataclass
import math
import copy

from datetime import datetime, timezone, timedelta

hkt = timezone(timedelta(hours=8), name="HKT")


@dataclass
class Account:
    account_id: str
    owner_name: str
    balance: float
    currency: str
    active: bool = True


class AccountManager:
    def __init__(self):
        self.accounts = {}
        self.history = {}

    def validate_acc(self, account: Account) -> bool:
        if not isinstance(account, Account):
            return False
        if not isinstance(account.account_id, str) or not account.account_id.strip():
            return False
        if not isinstance(account.owner_name, str) or not account.owner_name.strip():
            return False
        if (
            isinstance(account.balance, bool)
            or not isinstance(account.balance, (int, float))
            or account.balance < 0
        ):
            return False
        if not math.isfinite(account.balance):
            return False
        if not isinstance(account.currency, str) or account.currency not in {
            "HKD",
            "USD",
            "EUR",
        }:
            return False
        if account.account_id in self.accounts:
            return False
        if not isinstance(account.active, bool):
            return False
        return True

    def reg_acc(self, account: Account) -> bool:
        if not self.validate_acc(account):
            return False
        self.accounts[account.account_id] = account
        return True

    def deposit_funds(self, account_id: str, amount: float) -> bool:
        if (
            isinstance(amount, bool)
            or not isinstance(account_id, str)
            or not isinstance(amount, (int, float))
        ):
            return False
        if not math.isfinite(amount):
            return False
        if account_id not in self.accounts or amount <= 0:
            return False
        account: Account = self.accounts[account_id]
        if not account.active:
            return False

        account.balance += amount
        self._log(account_id, "DEPOSIT", amount, None)
        return True

    def transfer(self, from_account_id: str, to_account_id: str, amount: float) -> bool:
        if not isinstance(from_account_id, str) or from_account_id not in self.accounts:
            return False
        if not isinstance(to_account_id, str) or to_account_id not in self.accounts:
            return False
        if not from_account_id.strip() or not to_account_id.strip():
            return False
        if from_account_id == to_account_id:
            return False
        if (
            isinstance(amount, bool)
            or not isinstance(amount, (int, float))
            or amount <= 0
        ):
            return False
        if not math.isfinite(amount):
            return False
        account1: Account = self.accounts[from_account_id]
        account2: Account = self.accounts[to_account_id]
        if not account1.active or not account2.active:
            return False
        if account1.currency != account2.currency:
            return False
        if account1.balance < amount:
            return False

        account1.balance -= amount
        self._log(from_account_id, "TRANSFER_OUT", amount, to_account_id)
        account2.balance += amount
        self._log(to_account_id, "TRANSFER_IN", amount, from_account_id)
        return True

    def process_batch(self, transfers: list[tuple[str, str, float]]) -> bool:
        if not isinstance(transfers, list):
            return False
        if not transfers:
            return False

        for transfer in transfers:
            if not isinstance(transfer, tuple) or len(transfer) != 3:
                return False

        backup = copy.deepcopy(self.accounts)
        history_backup = copy.deepcopy(self.history)

        for from_account_id, to_account_id, amount in transfers:
            if not self.transfer(from_account_id, to_account_id, amount):
                self.accounts = backup
                self.history = history_backup
                return False

        return True

    def account_summary(self, currency: str) -> list[tuple[str, float]] | bool:
        if not isinstance(currency, str) or currency not in {"HKD", "USD", "EUR"}:
            return False

        # first get all the active accounts
        accounts = list(filter(lambda x: x.active, self.accounts.values()))
        # then get the account with the right currency
        accounts = list(filter(lambda x: x.currency == currency, accounts))

        res = []
        for account in accounts:
            res.append((account.account_id, account.balance))

        return sorted(res, key=lambda x: (-x[1], x[0]))

    def total_funds(self, currency: str) -> float | bool:
        if not isinstance(currency, str) or currency not in {"HKD", "USD", "EUR"}:
            return False

        accounts = list(filter(lambda x: x.active, self.accounts.values()))
        accounts = list(filter(lambda x: x.currency == currency, accounts))

        res = 0.0
        for account in accounts:
            res += account.balance

        return res

    def _log(
        self, account_id: str, action: str, amt: float, related_account_id: str | None
    ) -> None:
        ts = datetime.now(hkt).isoformat(timespec="seconds")
        record = f"{ts} | {action} | {amt:.2f}"

        if related_account_id is not None:
            record += f" | related account: {related_account_id}"

        self.history.setdefault(account_id, []).append(record)

    def transaction_history(self, account_id: str) -> list[str] | bool:
        if not isinstance(account_id, str) or not account_id.strip():
            return False
        if account_id not in self.accounts:
            return False
        return self.history.get(account_id, []).copy()
