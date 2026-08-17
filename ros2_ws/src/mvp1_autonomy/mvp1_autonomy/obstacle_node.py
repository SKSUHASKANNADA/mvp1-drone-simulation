import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool


class ObstacleNode(Node):
    def __init__(self) -> None:
        super().__init__("obstacle_node")

        self.declare_parameter("safety_hz", 20.0)
        self.declare_parameter("obstacle_distance_m", 1.0)
        self.declare_parameter("critical_distance_m", 0.6)

        self.obstacle_distance = float(self.get_parameter("obstacle_distance_m").value)
        self.critical_distance = float(self.get_parameter("critical_distance_m").value)
        safety_hz = float(self.get_parameter("safety_hz").value)

        self.last_front_min = math.inf
        self.stop_pub = self.create_publisher(Bool, "/mvp1/stop", 10)
        self.create_subscription(LaserScan, "/scan", self._scan_cb, 20)
        self.timer = self.create_timer(1.0 / safety_hz, self._tick)

        self.get_logger().info("obstacle_node started at 20 Hz target")

    def _scan_cb(self, msg: LaserScan) -> None:
        if not msg.ranges:
            return

        total = len(msg.ranges)
        center = total // 2
        window = max(3, total // 20)
        region = msg.ranges[max(0, center - window): min(total, center + window)]

        valid = [r for r in region if math.isfinite(r) and r > 0.05]
        self.last_front_min = min(valid) if valid else math.inf

    def _tick(self) -> None:
        stop = Bool()
        stop.data = self.last_front_min < self.obstacle_distance
        self.stop_pub.publish(stop)

        if self.last_front_min < self.critical_distance:
            self.get_logger().warn(
                f"Critical obstacle distance detected: {self.last_front_min:.2f} m"
            )


def main() -> None:
    rclpy.init()
    node = ObstacleNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
