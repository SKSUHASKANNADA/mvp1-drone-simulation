from typing import Any


class Node:
    def __init__(self, node_name: str) -> None:
        self.node_name = node_name

    def declare_parameter(self, name: str, value: Any = None) -> Any:
        return value

    def get_parameter(self, name: str) -> Any:
        return None

    def create_publisher(self, msg_type: Any, topic: str, qos_profile: Any) -> Any:
        return None

    def create_subscription(self, msg_type: Any, topic: str, callback: Any, qos_profile: Any) -> Any:
        return None

    def create_timer(self, timer_period_sec: float, callback: Any) -> Any:
        return None

    def get_clock(self) -> Any:
        return None

    def destroy_node(self) -> None:
        return None

    def get_logger(self) -> Any:
        return None
