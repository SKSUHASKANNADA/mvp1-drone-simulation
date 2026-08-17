import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan


class FakeScanNode(Node):
    def __init__(self) -> None:
        super().__init__("fake_scan_node")

        self.declare_parameter("publish_hz", 10.0)
        self.declare_parameter("frame_id", "base_scan")
        self.declare_parameter("range_min", 0.12)
        self.declare_parameter("range_max", 8.0)
        self.declare_parameter("sample_count", 360)

        publish_hz = float(self.get_parameter("publish_hz").value)
        self.frame_id = str(self.get_parameter("frame_id").value)
        self.range_min = float(self.get_parameter("range_min").value)
        self.range_max = float(self.get_parameter("range_max").value)
        self.sample_count = max(12, int(self.get_parameter("sample_count").value))

        self.publisher = self.create_publisher(LaserScan, "/scan", 10)
        self.timer = self.create_timer(1.0 / publish_hz, self._tick)

        self.get_logger().info("fake_scan_node publishing synthetic /scan data")

    def _tick(self) -> None:
        now = self.get_clock().now().to_msg()

        scan = LaserScan()
        scan.header.stamp = now
        scan.header.frame_id = self.frame_id
        scan.angle_min = -math.pi
        scan.angle_max = math.pi
        scan.angle_increment = (scan.angle_max - scan.angle_min) / float(self.sample_count)
        scan.time_increment = 0.0
        scan.scan_time = 0.0
        scan.range_min = self.range_min
        scan.range_max = self.range_max
        scan.ranges = [self.range_max] * self.sample_count
        scan.intensities = []

        self.publisher.publish(scan)


def main() -> None:
    rclpy.init()
    node = FakeScanNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()