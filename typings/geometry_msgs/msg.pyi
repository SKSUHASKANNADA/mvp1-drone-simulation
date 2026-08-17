class Vector3:
    x: float
    y: float
    z: float

class Twist:
    linear: Vector3
    angular: Vector3

class Point:
    x: float
    y: float
    z: float

class Quaternion:
    x: float
    y: float
    z: float
    w: float

class Pose:
    position: Point
    orientation: Quaternion

class PoseStamped:
    pose: Pose
