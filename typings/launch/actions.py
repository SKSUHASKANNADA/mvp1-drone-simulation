from typing import Any


class DeclareLaunchArgument:
    def __init__(self, name: str, default_value: Any = None, description: str = "") -> None:
        self.name = name
        self.default_value = default_value
        self.description = description


class ExecuteProcess:
    def __init__(self, cmd: Any = None, **kwargs: Any) -> None:
        self.cmd = cmd
        self.kwargs = kwargs


class IncludeLaunchDescription:
    def __init__(self, launch_description_source: Any, **kwargs: Any) -> None:
        self.launch_description_source = launch_description_source
        self.kwargs = kwargs
