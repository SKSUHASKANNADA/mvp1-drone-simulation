import math
import re
import shutil
import subprocess

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32


class SpeedTelemetryNode(Node):
    def __init__(self) -> None:
        super().__init__("speed_telemetry_node")

        self.declare_parameter("publish_hz", 2.0)
        self.declare_parameter("model_name", "x500")
        self.declare_parameter("speed_topic", "/mvp1/speed_mps")

        publish_hz = float(self.get_parameter("publish_hz").value)
        self.model_name = str(self.get_parameter("model_name").value)
        speed_topic = str(self.get_parameter("speed_topic").value)

        self.gz_bin = shutil.which("gz") or "gz"
        self._float_pattern = re.compile(r"\[\s*([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s*\]")
        self.last_pose: tuple[float, float, float] | None = None
        self.last_stamp = self.get_clock().now()

        self.speed_pub = self.create_publisher(Float32, speed_topic, 10)
        self.timer = self.create_timer(1.0 / publish_hz, self._tick)
        self.get_logger().info(f"speed_telemetry_node started on {speed_topic}")

    def _query_model_pose(self) -> tuple[float, float, float] | None:
        cmd = [self.gz_bin, "model", "-m", self.model_name, "-p"]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3.0, check=False)
        except subprocess.TimeoutExpired:
            return None

        if result.returncode != 0:
            return None

        matches = self._float_pattern.findall(result.stdout)
        if len(matches) < 2:
            return None

        px, py, pz = matches[0]
        return float(px), float(py), float(pz)

    def _tick(self) -> None:
        pose = self._query_model_pose()
        if pose is None:
            return

        now = self.get_clock().now()
        speed_mps = 0.0
        if self.last_pose is not None:
            dt = (now - self.last_stamp).nanoseconds / 1e9
            if dt > 1e-6:
                dx = pose[0] - self.last_pose[0]
                dy = pose[1] - self.last_pose[1]
                dz = pose[2] - self.last_pose[2]
                speed_mps = math.sqrt(dx * dx + dy * dy + dz * dz) / dt

        self.last_pose = pose
        self.last_stamp = now

        msg = Float32()
        msg.data = speed_mps
        self.speed_pub.publish(msg)

        self.get_logger().info(f"Drone speed: {speed_mps:.2f} m/s")


def main() -> None:
    rclpy.init()
    node = SpeedTelemetryNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
