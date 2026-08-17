import math
import random
import shutil
import subprocess

import rclpy
from rclpy.node import Node


class RandomFlyNode(Node):
    def __init__(self) -> None:
        super().__init__("random_fly_node")

        self.declare_parameter("world_name", "classroom_mvp1")
        self.declare_parameter("model_name", "x500_preview")
        self.declare_parameter("update_hz", 2.0)
        self.declare_parameter("x_limit", 3.2)
        self.declare_parameter("y_limit", 2.2)
        self.declare_parameter("z_height", 0.8)

        self.world_name = str(self.get_parameter("world_name").value)
        self.model_name = str(self.get_parameter("model_name").value)
        update_hz = float(self.get_parameter("update_hz").value)
        self.x_limit = float(self.get_parameter("x_limit").value)
        self.y_limit = float(self.get_parameter("y_limit").value)
        self.z_height = float(self.get_parameter("z_height").value)

        self.obstacles = [
            ("north_wall", 0.0, 3.0, 4.0, 0.1),
            ("south_wall", 0.0, -3.0, 4.0, 0.1),
            ("east_wall", 4.0, 0.0, 0.1, 3.0),
            ("west_wall", -4.0, 0.0, 0.1, 3.0),
            ("desk_block_1", -1.2, -0.8, 0.7, 0.35),
            ("desk_block_2", 1.5, 0.9, 0.8, 0.4),
            ("pillar_block", 0.3, -1.8, 0.25, 0.25),
        ]
        self.avoidance_distance = 0.85
        self.wall_buffer = 0.45

        self.x = -2.2
        self.y = -1.4
        self.yaw = 0.0
        self.v = 0.22
        self.yaw_rate = 0.0

        self.patrol_points = [
            (-2.2, -1.4),
            (2.2, -1.4),
            (2.2, 1.3),
            (-2.2, 1.3),
        ]
        self.patrol_index = 1
        self._set_next_patrol_target()

        self.gz_bin = shutil.which("gz") or "gz"
        self.timer = self.create_timer(1.0 / update_hz, self._tick)

        self.get_logger().info(
            "random_fly_node started: patrol demo for x500_preview in Gazebo with obstacle avoidance"
        )

    def _set_next_patrol_target(self) -> None:
        self.target_x, self.target_y = self.patrol_points[self.patrol_index]
        self.patrol_index = (self.patrol_index + 1) % len(self.patrol_points)
        self.v = random.uniform(0.18, 0.26)
        self.yaw_rate = random.uniform(-0.35, 0.35)
        self._steps_until_turn = random.randint(8, 18)

    def _avoidance_vector(self, x: float, y: float) -> tuple[float, float, float]:
        avoid_x = 0.0
        avoid_y = 0.0
        closest_distance = math.inf

        for _, center_x, center_y, half_x, half_y in self.obstacles:
            nearest_x = max(center_x - half_x, min(center_x + half_x, x))
            nearest_y = max(center_y - half_y, min(center_y + half_y, y))
            delta_x = x - nearest_x
            delta_y = y - nearest_y
            distance = math.hypot(delta_x, delta_y)

            if distance < closest_distance:
                closest_distance = distance

            influence = self.avoidance_distance
            if distance >= influence:
                continue

            if distance < 1e-6:
                center_delta_x = x - center_x
                center_delta_y = y - center_y
                distance = math.hypot(center_delta_x, center_delta_y)
                if distance < 1e-6:
                    center_delta_x = math.cos(self.yaw)
                    center_delta_y = math.sin(self.yaw)
                    distance = 1.0
                delta_x = center_delta_x
                delta_y = center_delta_y

            scale = (influence - distance) / influence
            norm = math.hypot(delta_x, delta_y)
            if norm > 1e-6:
                avoid_x += (delta_x / norm) * scale
                avoid_y += (delta_y / norm) * scale

        return avoid_x, avoid_y, closest_distance

    def _tick(self) -> None:
        dt = self.timer.timer_period_ns / 1e9

        self._steps_until_turn -= 1
        if self._steps_until_turn <= 0:
            self._set_next_patrol_target()

        to_target_x = self.target_x - self.x
        to_target_y = self.target_y - self.y
        target_distance = math.hypot(to_target_x, to_target_y)

        travel_x = to_target_x / target_distance if target_distance > 1e-6 else math.cos(self.yaw)
        travel_y = to_target_y / target_distance if target_distance > 1e-6 else math.sin(self.yaw)

        avoid_x, avoid_y, closest_distance = self._avoidance_vector(self.x, self.y)
        if math.hypot(avoid_x, avoid_y) > 0.0:
            travel_x += 3.2 * avoid_x
            travel_y += 3.2 * avoid_y
            self.yaw_rate *= 0.45
            if closest_distance < self.wall_buffer:
                self.v = min(self.v, 0.12)
            self._steps_until_turn = min(self._steps_until_turn, 4)

        desired_yaw = math.atan2(travel_y, travel_x)
        yaw_error = (desired_yaw - self.yaw + math.pi) % (2.0 * math.pi) - math.pi
        self.yaw += max(-0.75, min(0.75, yaw_error)) * 0.42 + self.yaw_rate * dt

        step_speed = self.v
        if closest_distance < self.avoidance_distance:
            step_speed *= max(0.35, closest_distance / self.avoidance_distance)

        self.x += step_speed * math.cos(self.yaw) * dt
        self.y += step_speed * math.sin(self.yaw) * dt

        if target_distance < 0.35:
            self._steps_until_turn = 0

        hit_x = self.x < -self.x_limit or self.x > self.x_limit
        hit_y = self.y < -self.y_limit or self.y > self.y_limit

        if hit_x:
            self.x = max(-self.x_limit, min(self.x_limit, self.x))
            self.yaw = math.pi - self.yaw
            self._steps_until_turn = 0

        if hit_y:
            self.y = max(-self.y_limit, min(self.y_limit, self.y))
            self.yaw = -self.yaw
            self._steps_until_turn = 0

        qz = math.sin(self.yaw * 0.5)
        qw = math.cos(self.yaw * 0.5)

        req = (
            f'name: "{self.model_name}" '
            f'position {{ x: {self.x:.3f} y: {self.y:.3f} z: {self.z_height:.3f} }} '
            f'orientation {{ x: 0 y: 0 z: {qz:.6f} w: {qw:.6f} }}'
        )

        cmd = [
            self.gz_bin,
            "service",
            "-s",
            f"/world/{self.world_name}/set_pose",
            "--reqtype",
            "gz.msgs.Pose",
            "--reptype",
            "gz.msgs.Boolean",
            "--timeout",
            "2000",
            "--req",
            req,
        ]

        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def main() -> None:
    rclpy.init()
    node = RandomFlyNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
