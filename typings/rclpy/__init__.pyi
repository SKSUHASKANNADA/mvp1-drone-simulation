from typing import Any, Optional

from .node import Node
from .qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy


def init(args: Optional[Any] = ...) -> None: ...

def spin(node: Any) -> None: ...

def shutdown() -> None: ...
