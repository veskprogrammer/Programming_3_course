"""Клиент для трёх видов потоковых вызовов gRPC."""
import time

import grpc

import stats_pb2
import stats_pb2_grpc


def numbers(values):
    for value in values:
        yield stats_pb2.Number(value=value)


def slow_numbers(values, delay=0.3):
    for value in values:
        print(f"  → отправляем {value}")
        yield stats_pb2.Number(value=value)
        time.sleep(delay)


def main() -> None:
    with grpc.insecure_channel('127.0.0.1:50053') as channel:
        stats_stub = stats_pb2_grpc.StatsStub(channel)
        # Серверный поток: ответы приходят по мере готовности
        start = time.monotonic()
        for reply in stats_stub.Countdown(stats_pb2.CountdownRequest(start=5), timeout=10):
            print(f"{time.monotonic() - start:4.1f} с: {reply.value}")

        summary = stats_stub.Sum(numbers([1, 2, 3.5, 10]), timeout=5)
        print(f"Сумма {summary.total} из {summary.count} чисел")

        for reply in stats_stub.RunningAverage(slow_numbers([10, 20, 30, 40]), timeout=10):
            print(f"  ← среднее после {reply.count} чисел: {reply.average}")

        # Отмена потока клиентом и ошибка INVALID_ARGUMENT
        responses = stats_stub.Countdown(stats_pb2.CountdownRequest(start=20), timeout=10)
        try:
            for reply in responses:
                print(reply.value, end=" ")
                if reply.value == 17:
                    responses.cancel()                  # больше не нужно
        except grpc.RpcError as error:
            print("\nВызов завершён:", error.code())

        try:
            list(stats_stub.Countdown(stats_pb2.CountdownRequest(start=-1), timeout=5))
        except grpc.RpcError as error:
            print("Ошибка:", error.code(), "—", error.details())


if __name__ == '__main__':
    main()
