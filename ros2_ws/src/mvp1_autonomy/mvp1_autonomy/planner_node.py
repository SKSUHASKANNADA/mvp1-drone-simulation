import json
import math

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_msgs.msg import Bool, String


class PlannerNode(Node):
    def __init__(self) -> None:
        super().__init__("planner_node")

        self.declare_parameter("linear_speed_mps", 0.25)
        self.declare_parameter("angular_speed_rps", 0.5)
        self.declare_parameter("planner_hz", 10.0)
        self.declare_parameter("llm_plan_topic", "/mvp1/llm_plan")

        self.linear_speed = float(self.get_parameter("linear_speed_mps").value)
        self.angular_speed = float(self.get_parameter("angular_speed_rps").value)
        planner_hz = float(self.get_parameter("planner_hz").value)
        llm_plan_topic = str(self.get_parameter("llm_plan_topic").value)

        self.stop_requested = True
        self.mission_active = False
        self.start_time = self.get_clock().now()

        self.cmd_pub = self.create_publisher(Twist, "/mvp1/cmd_vel", 10)
        self.create_subscription(Bool, "/mvp1/stop", self._stop_cb, 10)
        self.create_subscription(Bool, "/mvp1/mission_active", self._mission_cb, 10)
        self.create_subscription(String, llm_plan_topic, self._llm_plan_cb, 10)
        self.timer = self.create_timer(1.0 / planner_hz, self._tick)

        self.get_logger().info("planner_node started at 10 Hz target")

    def _stop_cb(self, msg: Bool) -> None:
        self.stop_requested = msg.data

    def _mission_cb(self, msg: Bool) -> None:
        self.mission_active = msg.data

    def _llm_plan_cb(self, msg: String) -> None:
        try:
            plan = json.loads(msg.data)
        except json.JSONDecodeError:
            self.get_logger().warn("Ignoring malformed LLM plan payload")
            return

        linear_speed = plan.get("linear_speed_mps")
        angular_speed = plan.get("angular_speed_rps")

        if isinstance(linear_speed, (int, float)) and linear_speed >= 0.0:
            self.linear_speed = float(linear_speed)

        if isinstance(angular_speed, (int, float)):
            self.angular_speed = float(angular_speed)

        if "mission_active" in plan:
            self.mission_active = bool(plan["mission_active"])

        self.get_logger().info(
            f"LLM plan applied: linear_speed={self.linear_speed:.2f} m/s angular_speed={self.angular_speed:.2f} rad/s"
        )

    def _tick(self) -> None:
        cmd = Twist()

        if not self.mission_active or self.stop_requested:
            self.cmd_pub.publish(cmd)
            return

        elapsed = (self.get_clock().now() - self.start_time).nanoseconds / 1e9

        # Slow sinusoidal yaw helps simple room coverage without full SLAM.
        cmd.linear.x = self.linear_speed
        cmd.angular.z = self.angular_speed * math.sin(0.3 * elapsed)

        self.cmd_pub.publish(cmd)


def main() -> None:
    rclpy.init()
    node = PlannerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
