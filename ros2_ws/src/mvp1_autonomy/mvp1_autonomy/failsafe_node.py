import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool


class FailsafeNode(Node):
    def __init__(self) -> None:
        super().__init__("failsafe_node")

        self.declare_parameter("heartbeat_timeout_s", 1.0)
        self.timeout_s = float(self.get_parameter("heartbeat_timeout_s").value)

        self.stop_pub = self.create_publisher(Bool, "/mvp1/stop", 10)
        self.last_scan_time = self.get_clock().now()

        self.create_subscription(LaserScan, "/scan", self._scan_cb, 20)
        self.timer = self.create_timer(0.05, self._tick)

        self.get_logger().info("failsafe_node active")

    def _scan_cb(self, _: LaserScan) -> None:
        self.last_scan_time = self.get_clock().now()

    def _tick(self) -> None:
        elapsed = (self.get_clock().now() - self.last_scan_time).nanoseconds / 1e9
        if elapsed > self.timeout_s:
            stop = Bool()
            stop.data = True
            self.stop_pub.publish(stop)
            self.get_logger().error(
                f"LiDAR stream timeout {elapsed:.2f}s, forcing stop"
            )


def main() -> None:
    rclpy.init()
    node = FailsafeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
