"""Итераторы и сопрограмма для вычисления чисел Фибоначчи."""
from .fibonacci import FibGetItem, FibIterator, fib_coroutine

__all__ = ["FibGetItem", "FibIterator", "fib_coroutine"]
