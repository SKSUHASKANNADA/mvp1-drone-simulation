from typing import Any

class DeclareLaunchArgument:
    def __init__(self, name: str, default_value: Any = ..., description: str = ...) -> None: ...

class ExecuteProcess:
    def __init__(self, cmd: Any = ..., **kwargs: Any) -> None: ...

class IncludeLaunchDescription:
    def __init__(self, launch_description_source: Any, **kwargs: Any) -> None: ...
