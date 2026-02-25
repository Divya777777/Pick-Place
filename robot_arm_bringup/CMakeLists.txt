cmake_minimum_required(VERSION 3.8)
project(robot_arm_bringup)

find_package(ament_cmake REQUIRED)

# Install launch files
install(DIRECTORY
  launch
  rviz
  config
  worlds
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
