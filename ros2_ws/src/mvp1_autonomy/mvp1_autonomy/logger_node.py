import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool
from std_msgs.msg import Float32


class LoggerNode(Node):
    def __init__(self) -> None:
        super().__init__("logger_node")

        self.declare_parameter("log_hz", 2.0)
        log_hz = float(self.get_parameter("log_hz").value)

        self.mission_active = False
        self.stop_flag = True
        self.scan_count = 0
        self.speed_mps = 0.0

        self.create_subscription(Bool, "/mvp1/mission_active", self._mission_cb, 20)
        self.create_subscription(Bool, "/mvp1/stop", self._stop_cb, 20)
        self.create_subscription(LaserScan, "/scan", self._scan_cb, 20)
        self.create_subscription(Float32, "/mvp1/speed_mps", self._speed_cb, 20)

        self.timer = self.create_timer(1.0 / log_hz, self._tick)

    def _mission_cb(self, msg: Bool) -> None:
        self.mission_active = msg.data

    def _stop_cb(self, msg: Bool) -> None:
        self.stop_flag = msg.data

    def _scan_cb(self, _: LaserScan) -> None:
        self.scan_count += 1

    def _speed_cb(self, msg: Float32) -> None:
        self.speed_mps = msg.data

    def _tick(self) -> None:
        self.get_logger().info(
            f"mission_active={self.mission_active} stop={self.stop_flag} speed={self.speed_mps:.2f} m/s scan_count={self.scan_count}"
        )


def main() -> None:
    rclpy.init()
    node = LoggerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
