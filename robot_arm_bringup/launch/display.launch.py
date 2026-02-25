"""
Launch file to display UR5e + Robotiq 2F-85 in RViz2 with joint_state_publisher_gui.
Usage:
  ros2 launch robot_arm_bringup display.launch.py
  ros2 launch robot_arm_bringup display.launch.py ur_type:=ur10e
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import (
    Command,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # ── Declare arguments ──────────────────────────────────────────────
    ur_type_arg = DeclareLaunchArgument(
        "ur_type",
        default_value="ur5e",
        description="UR robot type",
        choices=[
            "ur3", "ur5", "ur10",
            "ur3e", "ur5e", "ur7e", "ur10e", "ur12e", "ur16e",
            "ur8long", "ur15", "ur18", "ur20", "ur30",
        ],
    )

    # ── Robot description (xacro → URDF) ───────────────────────────────
    ur_type = LaunchConfiguration("ur_type")

    robot_description_content = Command(
        [
            PathJoinSubstitution([FindExecutable(name="xacro")]),
            " ",
            PathJoinSubstitution(
                [FindPackageShare("robot_arm_description"), "urdf", "ur5e_robotiq.urdf.xacro"]
            ),
            " ",
            "ur_type:=", ur_type,
            " ",
            "name:=ur",
            " ",
            "safety_limits:=true",
            " ",
            "use_fake_hardware:=true",
            " ",
            "fake_sensor_commands:=true",
        ]
    )
    robot_description = {
        "robot_description": ParameterValue(robot_description_content, value_type=str)
    }

    # ── RViz config ─────────────────────────────────────────────────────
    rviz_config = PathJoinSubstitution(
        [FindPackageShare("robot_arm_bringup"), "rviz", "view_robot.rviz"]
    )

    # ── Nodes ───────────────────────────────────────────────────────────
    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="both",
        parameters=[robot_description],
    )

    joint_state_publisher_gui_node = Node(
        package="joint_state_publisher_gui",
        executable="joint_state_publisher_gui",
        name="joint_state_publisher_gui",
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        arguments=["-d", rviz_config],
    )

    return LaunchDescription(
        [
            ur_type_arg,
            robot_state_publisher_node,
            joint_state_publisher_gui_node,
            rviz_node,
        ]
    )
