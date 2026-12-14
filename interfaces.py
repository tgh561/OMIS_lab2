"""Интерфейсы («interface») из базовой диаграммы классов.

Реализованы через abc.ABC / @abstractmethod, как рекомендует раздел 12 отчёта.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from models import Бронирование, Гость, Номер, Платеж


class ИнтерфейсСервисаБронирования(ABC):
    @abstractmethod
    def найтиСвободныеНомера(self, даты: str, кат: str) -> List[Номер]:
        ...

    @abstractmethod
    def создатьБронирование(self, гость: Гость, номер: Номер, даты: str, карта: str) -> Бронирование:
        ...

    @abstractmethod
    def отменитьБронирование(self, идБрони: int) -> None:
        ...

    @abstractmethod
    def зарегистрироватьЗаезд(self, идБрони: int) -> None:
        ...

    @abstractmethod
    def зарегистрироватьВыезд(self, идБрони: int) -> None:
        ...


class СервисВыдачиКлючей(ABC):
    @abstractmethod
    def выдатьКлюч(self, идНомера: int, гость: Гость) -> str:
        ...


class СтратегияРасчетаЦены(ABC):
    @abstractmethod
    def рассчитатьСтоимость(self, номер: Номер, даты: str) -> float:
        ...


class ПлатежныйШлюз(ABC):
    @abstractmethod
    def провестиОплату(self, сумма: float, карта: str) -> Платеж:
        ...
