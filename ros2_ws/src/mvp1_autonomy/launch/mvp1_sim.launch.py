import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    world_path = os.path.join("/workspaces/drone/sim/worlds", "classroom_mvp1.sdf")
    px4_model_path = "/workspaces/drone/PX4-Autopilot-v1.16/Tools/simulation/gz/models"

    return LaunchDescription(
        [
            ExecuteProcess(
                cmd=[
                    "bash",
                    "-lc",
                    "source /opt/ros/jazzy/setup.bash && export GZ_SIM_RENDER_ENGINE=${GZ_SIM_RENDER_ENGINE:-ogre} && export GZ_SIM_RESOURCE_PATH=/workspaces/drone/sim/worlds:" + px4_model_path + ":${GZ_SIM_RESOURCE_PATH:-} && exec gz sim "
                    + world_path,
                ],
                output="screen",
                shell=False,
            ),
            Node(
                package="mvp1_autonomy",
                executable="random_fly_node",
                name="random_fly_node",
                parameters=[
                    {
                        "world_name": "classroom_mvp1",
                        "model_name": "x500",
                        "update_hz": 2.0,
                        "x_limit": 3.2,
                        "y_limit": 2.2,
                        "z_height": 0.8,
                    }
                ],
                output="screen",
            ),
        ]
    )
