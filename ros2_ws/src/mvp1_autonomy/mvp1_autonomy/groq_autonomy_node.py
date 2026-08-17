import json
import os
import urllib.error
import urllib.request

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String


class GroqAutonomyNode(Node):
    def __init__(self) -> None:
        super().__init__("groq_autonomy_node")

        self.declare_parameter("api_key_env", "GROQ_API_KEY")
        self.declare_parameter("api_url", "https://api.groq.com/openai/v1/chat/completions")
        self.declare_parameter("model", "llama-3.1-8b-instant")
        self.declare_parameter(
            "mission_prompt",
            "Survey the classroom slowly, avoid obstacles, and land safely after 180 seconds.",
        )
        self.declare_parameter("publish_hz", 2.0)
        self.declare_parameter("default_linear_speed_mps", 0.25)
        self.declare_parameter("default_angular_speed_rps", 0.5)
        self.declare_parameter("mission_duration_s", 180)

        self.api_key_env = str(self.get_parameter("api_key_env").value)
        self.api_url = str(self.get_parameter("api_url").value)
        self.model = str(self.get_parameter("model").value)
        self.mission_prompt = str(self.get_parameter("mission_prompt").value)
        publish_hz = float(self.get_parameter("publish_hz").value)
        self.default_linear_speed = float(self.get_parameter("default_linear_speed_mps").value)
        self.default_angular_speed = float(self.get_parameter("default_angular_speed_rps").value)
        self.mission_duration_s = int(self.get_parameter("mission_duration_s").value)

        self.plan_topic = "/mvp1/llm_plan"
        self.plan_pub = self.create_publisher(String, self.plan_topic, 10)
        self.active_pub = self.create_publisher(Bool, "/mvp1/mission_active", 10)
        self.land_pub = self.create_publisher(Bool, "/mvp1/land_requested", 10)

        self.plan: dict[str, object] = self._fallback_plan("Waiting for Groq API key")
        self.plan_ready = False
        self.start_time = self.get_clock().now()

        self._refresh_plan()
        self.timer = self.create_timer(1.0 / publish_hz, self._tick)

    def _fallback_plan(self, summary: str) -> dict[str, object]:
        return {
            "summary": summary,
            "mission_active": False,
            "land_requested": True,
            "linear_speed_mps": self.default_linear_speed,
            "angular_speed_rps": self.default_angular_speed,
            "mission_duration_s": self.mission_duration_s,
        }

    def _extract_json(self, text: str) -> dict[str, object]:
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end < 0 or end <= start:
            raise ValueError("No JSON object found in Groq response")
        return json.loads(text[start : end + 1])

    def _to_int(self, value: object, default: int) -> int:
        if isinstance(value, bool):
            return default
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, str):
            try:
                return int(float(value))
            except ValueError:
                return default
        return default

    def _to_float(self, value: object, default: float) -> float:
        if isinstance(value, bool):
            return default
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                return default
        return default

    def _refresh_plan(self) -> None:
        api_key = os.getenv(self.api_key_env, "").strip()
        if not api_key:
            self.get_logger().error(
                f"Missing Groq API key. Set the {self.api_key_env} environment variable to enable LLM automation."
            )
            self.plan = self._fallback_plan("LLM automation disabled")
            self.plan_ready = True
            return

        system_prompt = (
            "You are a safety-first drone mission planner. "
            "Return JSON only with keys: summary, mission_active, land_requested, linear_speed_mps, angular_speed_rps, mission_duration_s. "
            "Keep linear_speed_mps at or below 0.30 and angular_speed_rps at or below 0.60 unless the prompt explicitly asks for slower motion. "
            "Use mission_active=true for safe indoor survey or patrol tasks, and set land_requested=true when the prompt asks to land or stop."
        )
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": self.mission_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 256,
        }

        request = urllib.request.Request(
            self.api_url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            self.get_logger().error(f"Groq request failed: {exc}")
            self.plan = self._fallback_plan("Groq request failed")
            self.plan_ready = True
            return

        try:
            content = payload["choices"][0]["message"]["content"]
            parsed = self._extract_json(content)
        except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self.get_logger().error(f"Unable to parse Groq response: {exc}")
            self.plan = self._fallback_plan("Groq response parse failed")
            self.plan_ready = True
            return

        plan = self._fallback_plan(str(parsed.get("summary", "Groq plan ready")))
        plan.update(parsed)
        plan["mission_duration_s"] = self._to_int(plan.get("mission_duration_s"), self.mission_duration_s)
        plan["linear_speed_mps"] = self._to_float(plan.get("linear_speed_mps"), self.default_linear_speed)
        plan["angular_speed_rps"] = self._to_float(plan.get("angular_speed_rps"), self.default_angular_speed)
        plan["mission_active"] = bool(plan.get("mission_active", False))
        plan["land_requested"] = bool(plan.get("land_requested", False))

        self.plan = plan
        self.plan_ready = True
        self.start_time = self.get_clock().now()
        self.get_logger().info(
            f"Groq plan ready: {self.plan['summary']} (active={self.plan['mission_active']} speed={self.plan['linear_speed_mps']:.2f} m/s)"
        )

    def _tick(self) -> None:
        if not self.plan_ready:
            self._refresh_plan()

        elapsed_s = (self.get_clock().now() - self.start_time).nanoseconds / 1e9
        mission_duration_s = self._to_float(self.plan.get("mission_duration_s"), float(self.mission_duration_s))
        active = bool(self.plan.get("mission_active", False)) and elapsed_s < mission_duration_s
        land_requested = bool(self.plan.get("land_requested", False)) or elapsed_s >= mission_duration_s

        plan_msg = String()
        plan_msg.data = json.dumps(self.plan, separators=(",", ":"))
        self.plan_pub.publish(plan_msg)

        active_msg = Bool()
        active_msg.data = active
        self.active_pub.publish(active_msg)

        land_msg = Bool()
        land_msg.data = land_requested
        self.land_pub.publish(land_msg)


def main() -> None:
    rclpy.init()
    node = GroqAutonomyNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()