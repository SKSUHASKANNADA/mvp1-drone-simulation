from typing import Any, Iterable


class LaunchDescription:
    def __init__(self, actions: Iterable[Any] = ()) -> None:
        self.actions = list(actions)
