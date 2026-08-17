from typing import Any


class IfCondition:
    def __init__(self, predicate: Any) -> None:
        self.predicate = predicate


class UnlessCondition:
    def __init__(self, predicate: Any) -> None:
        self.predicate = predicate
