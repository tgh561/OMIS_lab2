"""Классы данных («data») из базовой диаграммы классов.

Согласно разделу 12 отчёта, это «data»-классы: только поля, без бизнес-методов.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Гость:
    идГостя: int
    фио: str
    телефон: str
    email: str


@dataclass
class Сотрудник:
    идСотрудника: int
    фио: str
    должность: str


@dataclass
class Отзыв:
    идОтзыва: int
    текстКомментария: str
    оценка: int
    автор: Optional[Гость] = None


@dataclass
class КатегорияНомера:
    идКатегории: int
    название: str
    базовыйТарифЗаСутки: float
    вместимость: int


@dataclass
class Номер:
    идНомера: int
    номерКомнаты: int
    статус: str
    категория: КатегорияНомера


@dataclass
class Платеж:
    идПлатежа: int
    сумма: float
    датаТранзакции: str
    статусОплаты: str


@dataclass
class Бронирование:
    идБрони: int
    датаЗаезда: str
    датаВыезда: str
    итоговаяСтоимость: float
    статусБрони: str
    номер: Номер
    чекОплаты: Optional[Платеж] = None
    гость: Optional[Гость] = None
