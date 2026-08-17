import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool


class MissionNode(Node):
    def __init__(self) -> None:
        super().__init__("mission_node")

        self.declare_parameter("mission_duration_s", 180)
        self.duration_s = int(self.get_parameter("mission_duration_s").value)

        self.active_pub = self.create_publisher(Bool, "/mvp1/mission_active", 10)
        self.land_pub = self.create_publisher(Bool, "/mvp1/land_requested", 10)

        self.start_time = self.get_clock().now()
        self.done = False

        self.timer = self.create_timer(0.1, self._tick)
        self.get_logger().info(f"mission_node started for {self.duration_s} seconds")

    def _tick(self) -> None:
        elapsed = (self.get_clock().now() - self.start_time).nanoseconds / 1e9

        active_msg = Bool()
        land_msg = Bool()

        if elapsed < self.duration_s:
            active_msg.data = True
            land_msg.data = False
        else:
            if not self.done:
                self.get_logger().info("Mission time complete, requesting landing")
                self.done = True
            active_msg.data = False
            land_msg.data = True

        self.active_pub.publish(active_msg)
        self.land_pub.publish(land_msg)


def main() -> None:
    rclpy.init()
    node = MissionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
