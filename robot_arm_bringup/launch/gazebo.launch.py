"""
Launch UR5e + Robotiq 2F-85 in Gazebo Harmonic (Sim 8) with ros2_control.
Usage:
  ros2 launch robot_arm_bringup gazebo.launch.py
  ros2 launch robot_arm_bringup gazebo.launch.py ur_type:=ur10e
"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    RegisterEventHandler,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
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

    # ── Arguments ──────────────────────────────────────────────────────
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
    launch_rviz_arg = DeclareLaunchArgument(
        "launch_rviz", default_value="true", description="Launch RViz2?"
    )
    world_file_arg = DeclareLaunchArgument(
        "world_file", default_value="empty.sdf",
        description="Gazebo world file (absolute path or name from gz worlds collection)",
    )

    ur_type = LaunchConfiguration("ur_type")
    launch_rviz = LaunchConfiguration("launch_rviz")
    world_file = LaunchConfiguration("world_file")

    # ── Controllers config (UR + Robotiq) ──────────────────────────────
    controllers_file = PathJoinSubstitution(
        [FindPackageShare("robot_arm_bringup"), "config", "ur_robotiq_controllers.yaml"]
    )

    # ── Robot description (xacro → URDF) ───────────────────────────────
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
            "sim_ignition:=true",
            " ",
            "simulation_controllers:=", controllers_file,
        ]
    )
    robot_description = {
        "robot_description": ParameterValue(robot_description_content, value_type=str)
    }

    # ── RViz config ────────────────────────────────────────────────────
    rviz_config = PathJoinSubstitution(
        [FindPackageShare("robot_arm_bringup"), "rviz", "view_robot.rviz"]
    )

    # ── Nodes ──────────────────────────────────────────────────────────
    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="both",
        parameters=[{"use_sim_time": True}, robot_description],
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        arguments=["-d", rviz_config],
        condition=IfCondition(launch_rviz),
    )

    # ── Controller spawners ────────────────────────────────────────────
    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager", "/controller_manager",
        ],
    )

    joint_trajectory_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_trajectory_controller",
            "-c", "/controller_manager",
        ],
    )

    gripper_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "robotiq_gripper_controller",
            "-c", "/controller_manager",
        ],
    )

    # ── Joint control GUI (rqt) ────────────────────────────────────────
    rqt_joint_controller = Node(
        package="rqt_joint_trajectory_controller",
        executable="rqt_joint_trajectory_controller",
        name="rqt_joint_trajectory_controller",
        output="screen",
    )

    # Delay RViz until joint_state_broadcaster is ready
    delay_rviz = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=joint_state_broadcaster_spawner,
            on_exit=[rviz_node],
        ),
        condition=IfCondition(launch_rviz),
    )

    # Delay rqt controller GUI until joint_trajectory_controller is spawned
    delay_rqt = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=joint_trajectory_controller_spawner,
            on_exit=[rqt_joint_controller],
        ),
    )

    # ── Gazebo ─────────────────────────────────────────────────────────
    gz_sim_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [FindPackageShare("ros_gz_sim"), "/launch/gz_sim.launch.py"]
        ),
        launch_arguments={"gz_args": [" -r -v 4 ", world_file]}.items(),
    )

    gz_spawn_entity = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-string", robot_description_content,
            "-name", "ur",
            "-allow_renaming", "true",
        ],
    )

    # Bridge /clock from Gazebo to ROS
    gz_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock",
        ],
        output="screen",
    )

    return LaunchDescription(
        [
            # Arguments
            ur_type_arg,
            launch_rviz_arg,
            world_file_arg,
            # Gazebo
            gz_sim_launch,
            gz_spawn_entity,
            gz_bridge,
            # ROS nodes
            robot_state_publisher_node,
            joint_state_broadcaster_spawner,
            joint_trajectory_controller_spawner,
            gripper_controller_spawner,
            delay_rviz,
            delay_rqt,
        ]
    )
