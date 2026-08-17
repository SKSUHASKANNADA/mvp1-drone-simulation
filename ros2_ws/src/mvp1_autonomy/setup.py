from setuptools import setup
from glob import glob

package_name = "mvp1_autonomy"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="MVP1 Team",
    maintainer_email="team@example.com",
    description="MVP1 autonomous drone simulation package",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "planner_node = mvp1_autonomy.planner_node:main",
            "obstacle_node = mvp1_autonomy.obstacle_node:main",
            "mission_node = mvp1_autonomy.mission_node:main",
            "failsafe_node = mvp1_autonomy.failsafe_node:main",
            "logger_node = mvp1_autonomy.logger_node:main",
            "fake_scan_node = mvp1_autonomy.fake_scan_node:main",
            "random_fly_node = mvp1_autonomy.random_fly_node:main",
            "slam_viz_node = mvp1_autonomy.slam_viz_node:main",
            "speed_telemetry_node = mvp1_autonomy.speed_telemetry_node:main",
            "groq_autonomy_node = mvp1_autonomy.groq_autonomy_node:main",
            "px4_offboard_node = mvp1_autonomy.px4_offboard_node:main",
        ],
    },
)
