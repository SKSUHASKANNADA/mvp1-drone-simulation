import os
import subprocess


def main() -> int:
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = (
        "/opt/ros/jazzy/lib:"
        "/opt/ros/jazzy/opt/gz_utils_vendor/lib:"
        "/opt/ros/jazzy/opt/gz_transport_vendor/lib:"
        "/opt/ros/jazzy/opt/gz_sim_vendor/lib:"
        "/opt/ros/jazzy/opt/gz_msgs_vendor/lib:"
        "/opt/ros/jazzy/opt/gz_tools_vendor/lib:"
        "/opt/ros/jazzy/opt/gz_common_vendor/lib:"
        + env.get("LD_LIBRARY_PATH", "")
    )

    cmd = [
        "/opt/ros/jazzy/opt/gz_tools_vendor/bin/gz",
        "service",
        "-s",
        "/world/classroom_mvp1/create",
        "--reqtype",
        "gz.msgs.EntityFactory",
        "--reptype",
        "gz.msgs.Boolean",
        "--timeout",
        "5000",
        "--req",
        'name: "x500" sdf_filename: "model://x500"',
    ]
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    print(res.stdout)
    print(res.stderr)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
