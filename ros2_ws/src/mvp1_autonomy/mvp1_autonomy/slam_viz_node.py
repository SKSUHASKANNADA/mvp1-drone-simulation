import math
import re
import shutil
import subprocess

import rclpy
from geometry_msgs.msg import Pose, PoseStamped, Quaternion
from nav_msgs.msg import OccupancyGrid, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy


class SlamVizNode(Node):
    def __init__(self) -> None:
        super().__init__("slam_viz_node")

        self.declare_parameter("publish_hz", 2.0)
        self.declare_parameter("model_name", "x500_preview")
        self.declare_parameter("world_frame", "map")
        self.declare_parameter("map_resolution_m", 0.1)
        self.declare_parameter("map_width_m", 10.0)
        self.declare_parameter("map_height_m", 8.0)
        self.declare_parameter("map_origin_x_m", -5.0)
        self.declare_parameter("map_origin_y_m", -4.0)

        publish_hz = float(self.get_parameter("publish_hz").value)
        self.model_name = str(self.get_parameter("model_name").value)
        self.frame_id = str(self.get_parameter("world_frame").value)
        self.resolution = float(self.get_parameter("map_resolution_m").value)
        self.map_width_m = float(self.get_parameter("map_width_m").value)
        self.map_height_m = float(self.get_parameter("map_height_m").value)
        self.origin_x = float(self.get_parameter("map_origin_x_m").value)
        self.origin_y = float(self.get_parameter("map_origin_y_m").value)

        self.width_cells = max(10, int(round(self.map_width_m / self.resolution)))
        self.height_cells = max(10, int(round(self.map_height_m / self.resolution)))
        self.size = self.width_cells * self.height_cells

        self.grid = [-1] * self.size
        self.obstacle_mask = [False] * self.size
        self.last_drone_index = None

        self.gz_bin = shutil.which("gz") or "gz"
        self._float_pattern = re.compile(r"\[\s*([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s*\]")

        map_qos = QoSProfile(depth=1)
        map_qos.durability = DurabilityPolicy.TRANSIENT_LOCAL
        map_qos.reliability = ReliabilityPolicy.RELIABLE

        self.map_pub = self.create_publisher(OccupancyGrid, "/map", map_qos)
        self.path_pub = self.create_publisher(Path, "/slam_path", 10)
        self.path_msg = Path()
        self.path_msg.header.frame_id = self.frame_id

        self._stamp_static_obstacles()
        self.timer = self.create_timer(1.0 / publish_hz, self._tick)
        self.get_logger().info("slam_viz_node started: publishing /map and /slam_path")

    def _world_to_grid(self, x: float, y: float) -> tuple[int, int]:
        gx = int((x - self.origin_x) / self.resolution)
        gy = int((y - self.origin_y) / self.resolution)
        return gx, gy

    def _to_index(self, gx: int, gy: int) -> int:
        return gy * self.width_cells + gx

    def _inside_grid(self, gx: int, gy: int) -> bool:
        return 0 <= gx < self.width_cells and 0 <= gy < self.height_cells

    def _mark_rect(self, center_x: float, center_y: float, half_x: float, half_y: float, value: int) -> None:
        min_x = center_x - half_x
        max_x = center_x + half_x
        min_y = center_y - half_y
        max_y = center_y + half_y

        gx0, gy0 = self._world_to_grid(min_x, min_y)
        gx1, gy1 = self._world_to_grid(max_x, max_y)

        for gy in range(min(gy0, gy1), max(gy0, gy1) + 1):
            for gx in range(min(gx0, gx1), max(gx0, gx1) + 1):
                if not self._inside_grid(gx, gy):
                    continue
                idx = self._to_index(gx, gy)
                self.grid[idx] = value
                self.obstacle_mask[idx] = True

    def _stamp_static_obstacles(self) -> None:
        obstacles = [
            (0.0, 3.0, 4.0, 0.1),
            (0.0, -3.0, 4.0, 0.1),
            (4.0, 0.0, 0.1, 3.0),
            (-4.0, 0.0, 0.1, 3.0),
            (-1.2, -0.8, 0.7, 0.35),
            (1.5, 0.9, 0.8, 0.4),
            (0.3, -1.8, 0.25, 0.25),
        ]
        for cx, cy, hx, hy in obstacles:
            self._mark_rect(cx, cy, hx, hy, 100)

    def _mark_explored(self, x: float, y: float, radius_m: float = 0.4) -> int | None:
        gx, gy = self._world_to_grid(x, y)
        if not self._inside_grid(gx, gy):
            return None

        radius_cells = max(1, int(radius_m / self.resolution))
        for dy in range(-radius_cells, radius_cells + 1):
            for dx in range(-radius_cells, radius_cells + 1):
                ngx = gx + dx
                ngy = gy + dy
                if not self._inside_grid(ngx, ngy):
                    continue
                if dx * dx + dy * dy > radius_cells * radius_cells:
                    continue
                idx = self._to_index(ngx, ngy)
                if not self.obstacle_mask[idx]:
                    self.grid[idx] = 0

        return self._to_index(gx, gy)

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

        px, py, _ = matches[0]
        _, _, yaw = matches[1]
        return float(px), float(py), float(yaw)

    def _yaw_to_quaternion(self, yaw: float) -> Quaternion:
        q = Quaternion()
        q.z = math.sin(yaw * 0.5)
        q.w = math.cos(yaw * 0.5)
        return q

    def _tick(self) -> None:
        pose = self._query_model_pose()
        if pose is None:
            return

        x, y, yaw = pose
        drone_idx = self._mark_explored(x, y)
        if drone_idx is not None:
            if self.last_drone_index is not None and not self.obstacle_mask[self.last_drone_index]:
                self.grid[self.last_drone_index] = 0
            if not self.obstacle_mask[drone_idx]:
                self.grid[drone_idx] = 50
            self.last_drone_index = drone_idx

        now = self.get_clock().now().to_msg()

        map_msg = OccupancyGrid()
        map_msg.header.stamp = now
        map_msg.header.frame_id = self.frame_id
        map_msg.info.map_load_time = now
        map_msg.info.resolution = self.resolution
        map_msg.info.width = self.width_cells
        map_msg.info.height = self.height_cells
        map_msg.info.origin = Pose()
        map_msg.info.origin.position.x = self.origin_x
        map_msg.info.origin.position.y = self.origin_y
        map_msg.info.origin.orientation.w = 1.0
        map_msg.data = self.grid
        self.map_pub.publish(map_msg)

        pose_stamped = PoseStamped()
        pose_stamped.header.stamp = now
        pose_stamped.header.frame_id = self.frame_id
        pose_stamped.pose.position.x = x
        pose_stamped.pose.position.y = y
        pose_stamped.pose.orientation = self._yaw_to_quaternion(yaw)
        self.path_msg.header.stamp = now
        self.path_msg.poses.append(pose_stamped)
        if len(self.path_msg.poses) > 2000:
            self.path_msg.poses = self.path_msg.poses[-2000:]
        self.path_pub.publish(self.path_msg)


def main() -> None:
    rclpy.init()
    node = SlamVizNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
