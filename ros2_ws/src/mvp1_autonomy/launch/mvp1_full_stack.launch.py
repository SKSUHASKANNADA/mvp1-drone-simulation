import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description() -> LaunchDescription:
    pkg_share = get_package_share_directory("mvp1_autonomy")
    sim_launch = os.path.join(pkg_share, "launch", "mvp1_sim.launch.py")

    px4_root_arg = DeclareLaunchArgument(
        "px4_root",
        default_value="/workspaces/drone/PX4-Autopilot",
        description="Path to PX4-Autopilot checkout",
    )

    gz_world_arg = DeclareLaunchArgument(
        "gz_world",
        default_value="classroom_mvp1",
        description="Gazebo Harmonic world name for PX4 SITL",
    )

    px4_root = LaunchConfiguration("px4_root")
    gz_world = LaunchConfiguration("gz_world")

    gz_process = ExecuteProcess(
        cmd=[
            "bash",
            "-c",
            [
                "source /opt/ros/jazzy/setup.bash && "
                "export GZ_SIM_RESOURCE_PATH=/workspaces/drone/sim/worlds:",
                px4_root,
                "/Tools/simulation/gz/models:${GZ_SIM_RESOURCE_PATH:-} && "
                "export GZ_SIM_RENDER_ENGINE=${GZ_SIM_RENDER_ENGINE:-ogre} && "
                "gz sim -r -s /workspaces/drone/sim/worlds/",
                gz_world,
                ".sdf",
            ],
        ],
        output="screen",
        shell=False,
    )

    px4_process = ExecuteProcess(
        cmd=[
            "bash",
            "-c",
            [
                "source /opt/ros/jazzy/setup.bash && "
                "cd ",
                px4_root,
                " && "
                "export R=",
                px4_root,
                "/build/px4_sitl_default/ && "
                "export PX4_SIMULATOR=gz && "
                "export PX4_SIM_MODEL=gz_x500 && "
                "export PX4_GZ_WORLDS=/workspaces/drone/sim/worlds && "
                "export GZ_SIM_RESOURCE_PATH=/workspaces/drone/sim/worlds:",
                px4_root,
                "/Tools/simulation/gz/models:",
                px4_root,
                "/Tools/simulation/gz/models:${GZ_SIM_RESOURCE_PATH:-} && "
                "export LD_LIBRARY_PATH=/opt/ros/jazzy/lib:/opt/ros/jazzy/opt/gz_utils_vendor/lib:/opt/ros/jazzy/opt/gz_transport_vendor/lib:/opt/ros/jazzy/opt/gz_sim_vendor/lib:/opt/ros/jazzy/opt/gz_msgs_vendor/lib:/opt/ros/jazzy/opt/gz_tools_vendor/lib:/opt/ros/jazzy/opt/gz_common_vendor/lib:${LD_LIBRARY_PATH:-} && "
                "export PX4_GZ_STANDALONE=1 && "
                "export PX4_GZ_WORLD=",
                gz_world,
                " && "
                "export PX4_GZ_MODEL=x500 && "
                "for _ in $(seq 1 20); do "
                "if gz service -l | grep -q '/world/",
                gz_world,
                "/create'; then break; fi; "
                "sleep 1; "
                "done && "
                "if pgrep -x px4 >/dev/null 2>&1; then "
                "echo '[MVP1] PX4 already running, skipping duplicate start.'; "
                "elif [ -x ./build/px4_sitl_default/bin/px4 ]; then "
                "echo '[MVP1] Using cached PX4 binary (fast start).' && "
                "cd ./build/px4_sitl_default && "
                "./bin/px4 -s ./etc/init.d-posix/rcS; "
                "else "
                "echo '[MVP1] PX4 binary not found, building once...' && "
                "make px4_sitl; "
                "fi"
            ],
        ],
        output="screen",
        shell=False,
    )

    autonomy = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(sim_launch),
    )

    return LaunchDescription(
        [
            px4_root_arg,
            gz_world_arg,
            gz_process,
            px4_process,
            autonomy,
        ]
    )
