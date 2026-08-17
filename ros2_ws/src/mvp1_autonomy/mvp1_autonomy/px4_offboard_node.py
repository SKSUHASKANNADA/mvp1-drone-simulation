import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

from geometry_msgs.msg import Twist
from std_msgs.msg import Bool

from px4_msgs.msg import OffboardControlMode
from px4_msgs.msg import TrajectorySetpoint
from px4_msgs.msg import VehicleCommand
from px4_msgs.msg import VehicleStatus


class PX4OffboardNode(Node):
    def __init__(self) -> None:
        super().__init__("px4_offboard_node")

        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )

        self.offboard_control_mode_publisher = self.create_publisher(
            OffboardControlMode, "/fmu/in/offboard_control_mode", 10
        )
        self.trajectory_setpoint_publisher = self.create_publisher(
            TrajectorySetpoint, "/fmu/in/trajectory_setpoint", 10
        )
        self.vehicle_command_publisher = self.create_publisher(
            VehicleCommand, "/fmu/in/vehicle_command", 10
        )

        self.vehicle_status_subscriber = self.create_subscription(
            VehicleStatus, "/fmu/out/vehicle_status", self.vehicle_status_callback, qos_profile
        )

        self.cmd_vel_subscriber = self.create_subscription(
            Twist, "/mvp1/cmd_vel", self.cmd_vel_callback, 10
        )
        self.mission_active_subscriber = self.create_subscription(
            Bool, "/mvp1/mission_active", self.mission_active_callback, 10
        )

        self.timer = self.create_timer(0.1, self.timer_callback)

        self.nav_state = VehicleStatus.NAVIGATION_STATE_MAX
        self.arming_state = VehicleStatus.ARMING_STATE_DISARMED
        
        self.cmd_vel = Twist()
        self.mission_active = False
        
        # State to ensure we only try to arm/offboard once per mission activation
        self.has_armed = False

        self.get_logger().info("PX4 Offboard Node started.")

    def vehicle_status_callback(self, vehicle_status: VehicleStatus) -> None:
        self.nav_state = vehicle_status.nav_state
        self.arming_state = vehicle_status.arming_state

    def cmd_vel_callback(self, msg: Twist) -> None:
        self.cmd_vel = msg

    def mission_active_callback(self, msg: Bool) -> None:
        if msg.data and not self.mission_active:
            self.has_armed = False
        self.mission_active = msg.data

    def publish_offboard_control_mode(self) -> None:
        msg = OffboardControlMode()
        msg.position = False
        msg.velocity = True
        msg.acceleration = False
        msg.attitude = False
        msg.body_rate = False
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.offboard_control_mode_publisher.publish(msg)

    def publish_trajectory_setpoint(self) -> None:
        msg = TrajectorySetpoint()
        
        # We need to map geometry_msgs/Twist (FLU/ENU) to PX4 NED frame.
        # ROS Twist: +X is Forward, +Y is Left, +Z is Up
        # PX4 NED: +X is North (Forward), +Y is East (Right), +Z is Down
        
        if self.mission_active:
            msg.velocity[0] = self.cmd_vel.linear.x
            msg.velocity[1] = -self.cmd_vel.linear.y
            msg.velocity[2] = 0.0 # Maintain altitude or rely on position controller
            msg.yawspeed = -self.cmd_vel.angular.z
        else:
            msg.velocity[0] = 0.0
            msg.velocity[1] = 0.0
            msg.velocity[2] = 0.0
            msg.yawspeed = 0.0

        # Maintain a slight negative velocity in Z to stay off the ground if needed?
        # Actually in velocity mode without position control, Z=0 might drift. 
        # For MVP1, we will just set Z=0 and hope it hovers, or set a Z position.
        msg.position[0] = float('nan')
        msg.position[1] = float('nan')
        
        # If we want it to maintain a certain height, we should set Z position instead of velocity.
        if self.mission_active:
            msg.position[2] = -1.5 # 1.5 meters altitude (NED is negative up)
        else:
            msg.position[2] = float('nan')

        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.trajectory_setpoint_publisher.publish(msg)

    def publish_vehicle_command(self, command: int, **params) -> None:
        msg = VehicleCommand()
        msg.command = command
        msg.param1 = params.get("param1", 0.0)
        msg.param2 = params.get("param2", 0.0)
        msg.param3 = params.get("param3", 0.0)
        msg.param4 = params.get("param4", 0.0)
        msg.param5 = params.get("param5", 0.0)
        msg.param6 = params.get("param6", 0.0)
        msg.param7 = params.get("param7", 0.0)
        msg.target_system = 1
        msg.target_component = 1
        msg.source_system = 1
        msg.source_component = 1
        msg.from_external = True
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.vehicle_command_publisher.publish(msg)

    def arm(self) -> None:
        self.publish_vehicle_command(
            VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, param1=1.0
        )
        self.get_logger().info("Arm command sent")

    def disarm(self) -> None:
        self.publish_vehicle_command(
            VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, param1=0.0
        )
        self.get_logger().info("Disarm command sent")

    def engage_offboard_mode(self) -> None:
        self.publish_vehicle_command(
            VehicleCommand.VEHICLE_CMD_DO_SET_MODE, param1=1.0, param2=6.0
        )
        self.get_logger().info("Offboard mode command sent")

    def timer_callback(self) -> None:
        if self.mission_active:
            # We must constantly publish offboard control mode for PX4 to stay in offboard
            self.publish_offboard_control_mode()
            self.publish_trajectory_setpoint()

            if not self.has_armed:
                if self.arming_state != VehicleStatus.ARMING_STATE_ARMED:
                    self.arm()
                elif self.nav_state != VehicleStatus.NAVIGATION_STATE_OFFBOARD:
                    self.engage_offboard_mode()
                else:
                    self.has_armed = True
        else:
            if self.has_armed:
                self.publish_offboard_control_mode()
                # Command to land if mission is not active
                self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_NAV_LAND)
                self.has_armed = False

def main(args=None) -> None:
    rclpy.init(args=args)
    node = PX4OffboardNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()
