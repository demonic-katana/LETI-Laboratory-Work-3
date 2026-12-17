from statistics import median
from time import perf_counter

CLOSED = "Закрыт"
OPEN = "Открыт"
ERROR = "Ошибка"
STATES = (CLOSED, OPEN, ERROR)
EVENTS = ("карта", "толкнуть", "пройти")
INITIAL_STATE = CLOSED

TRANSITIONS = {
    CLOSED: {"карта": OPEN, "толкнуть": ERROR, "пройти": ERROR},
    OPEN: {"карта": OPEN, "толкнуть": CLOSED, "пройти": CLOSED},
    ERROR: {"карта": OPEN, "толкнуть": ERROR, "пройти": ERROR},
}

MOORE_OUTPUTS = {
    CLOSED: "Проход закрыт",
    OPEN: "Проход разрешён",
    ERROR: "Ошибка: попытка прохода без оплаты",
}

MEALY_OUTPUTS = {
    CLOSED: {
        "карта": "Карта принята, проход открыт",
        "толкнуть": "Тревога: попытка толкнуть закрытый турникет",
        "пройти": "Тревога: проход без оплаты",
    },
    OPEN: {
        "карта": "Повторное прикладывание карты",
        "толкнуть": "Проход выполнен, турникет закрыт",
        "пройти": "Проход выполнен, турникет закрыт",
    },
    ERROR: {
        "карта": "Карта принята, ошибка сброшена",
        "толкнуть": "Ошибка: турникет заблокирован",
        "пройти": "Ошибка: турникет заблокирован",
    },
}


def check_model():
    """Проверить полноту таблиц и детерминированность переходов."""
    if set(TRANSITIONS) != set(STATES) or set(MOORE_OUTPUTS) != set(STATES):
        raise ValueError("Не все состояния описаны")
    if set(MEALY_OUTPUTS) != set(STATES):
        raise ValueError("Не все состояния автомата Мили описаны")
    for state in STATES:
        if set(TRANSITIONS[state]) != set(EVENTS):
            raise ValueError(f"Не все переходы определены для состояния {state}")
        if set(MEALY_OUTPUTS[state]) != set(EVENTS):
            raise ValueError(f"Не все выходы Мили определены для состояния {state}")
        if any(target not in STATES for target in TRANSITIONS[state].values()):
            raise ValueError(f"Неизвестное целевое состояние для {state}")
    # Каждой паре соответствует ровно одно состояние — это ДКА.
    return True


def next_state(state, event):
    if event not in EVENTS:
        raise ValueError(f"Неизвестное событие {event!r}; допустимы: {', '.join(EVENTS)}")
    return TRANSITIONS[state][event]


class MooreMachine:
    def __init__(self):
        self.state = INITIAL_STATE

    def process(self, event):
        self.state = next_state(self.state, event)

    def get_output(self):
        return MOORE_OUTPUTS[self.state]


class MealyMachine:
    def __init__(self):
        self.state = INITIAL_STATE

    def process(self, event):
        # Важно сохранить состояние ДО перехода.
        action = MEALY_OUTPUTS[self.state][event] if event in EVENTS else None
        self.state = next_state(self.state, event)
        return action


MARKOV_RULES = (
    ("C", "карта "),
    ("T", "толкнуть "),
    ("P", "пройти "),
)


def markov(text, max_steps=10000):
    if not isinstance(text, str) or any(c not in "CTP" for c in text):
        raise ValueError("Для алгоритма Маркова допустима только строка из C, T, P")
    history = [text]
    for _ in range(max_steps):
        for old, new in MARKOV_RULES:
            index = text.find(old)
            if index != -1:
                text = text[:index] + new + text[index + len(old):]
                history.append(text)
                break
        else:
            return text.strip(), history
    raise RuntimeError("Превышено допустимое число шагов алгоритма Маркова")


def benchmark(events, repeats=7):
    """Замер одинаковых входов с получением выхода каждого автомата."""
    times = {"Мур": [], "Мили": []}
    for trial in range(repeats):
        # Чередуем порядок замеров для уменьшения систематического смещения.
        order = ("Мур", "Мили") if trial % 2 == 0 else ("Мили", "Мур")
        for name in order:
            machine = MooreMachine() if name == "Мур" else MealyMachine()
            start = perf_counter()
            if name == "Мур":
                for event in events:
                    machine.process(event)
                    machine.get_output()
            else:
                for event in events:
                    machine.process(event)
            times[name].append(perf_counter() - start)
    return median(times["Мур"]), median(times["Мили"])


def print_transition_table():
    print("\nТаблица переходов")
    print(f"{'Состояние':<12} | {'карта':<12} | {'толкнуть':<12} | {'пройти':<12}")
    print("-" * 57)
    for state in STATES:
        row = TRANSITIONS[state]
        print(f"{state:<12} | {row['карта']:<12} | {row['толкнуть']:<12} | {row['пройти']:<12}")


def demonstrate():
    sequence = ("карта", "пройти", "толкнуть", "карта", "толкнуть", "карта", "пройти")
    moore = MooreMachine()
    mealy = MealyMachine()
    print("\nДемонстрация одинаковой последовательности событий")
    print("Начальное состояние:", INITIAL_STATE)
    print("Начальный выход Мура:", moore.get_output())
    for event in sequence:
        moore.process(event)
        mealy_output = mealy.process(event)
        assert moore.state == mealy.state
        print(f"{event:<10} | Состояние: {moore.state:<7} | "
              f"Мур: {moore.get_output()} | Мили: {mealy_output}")


def main():
    print("Лабораторная работа № 3. Вариант 29 — турникет метро")
    check_model()
    print("Состояния:", ", ".join(STATES))
    print("Входной алфавит:", ", ".join(EVENTS))
    print("Выходной алфавит Мура:", "; ".join(MOORE_OUTPUTS.values()))
    print("Выходной алфавит Мили:", "; ".join(dict.fromkeys(
        action for outputs in MEALY_OUTPUTS.values() for action in outputs.values()
    )))
    print("Тип автомата: ДКА (для каждой пары состояние/событие переход единственный)")
    print_transition_table()
    demonstrate()

    events = ("карта", "пройти", "толкнуть", "карта", "толкнуть") * 2000
    moore_time, mealy_time = benchmark(events)
    print("\nСравнение времени (медиана 7 прогонов по 10 000 событий):")
    print(f"Мур:  {moore_time:.6f} с")
    print(f"Мили: {mealy_time:.6f} с")
    print("Кто быстрее, зависит от реализации и условий измерения.")

    source = "CPTCP"
    result, steps = markov(source)
    print("\nНормальный алгоритм Маркова (декодирование обозначений событий)")
    print("Правила: C → карта; T → толкнуть; P → пройти")
    print("Исходная строка:", source)
    for number, step in enumerate(steps[1:], 1):
        print(f"Шаг {number}: {step}")
    print("Результат:", result)


if __name__ == "__main__":
    main()
