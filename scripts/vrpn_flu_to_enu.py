#!/usr/bin/env python3
"""Convert Motive/VRPN FLU pose/twist to MAVROS ENU.

Pose:  FLU + mm      -> ENU + m     -> typically /vrpn_enu/pose
Twist: FLU + mm/s    -> ENU + m/s   -> typically /vrpn_enu/twist
       (angular assumed rad/s, axis-rotated like linear)

MAVROS then converts ENU -> NED for ArduPilot
(VISION_POSITION_ESTIMATE / VISION_SPEED_ESTIMATE).
"""
from __future__ import print_function

import math

import rospy
from geometry_msgs.msg import PoseStamped, TwistStamped


def flu_vec_to_enu(x, y, z, scale=1.0):
    """Rotate FLU vector to ENU and apply scale (e.g. 0.001 for mm->m)."""
    return (-y * scale, x * scale, z * scale)


def flu_quat_to_enu(qx, qy, qz, qw):
    """q_enu = q_rotz(+90deg) * q_flu"""
    s = math.sin(math.pi / 4.0)
    c = math.cos(math.pi / 4.0)
    rx, ry, rz, rw = 0.0, 0.0, s, c
    ox = rw * qx + rx * qw + ry * qz - rz * qy
    oy = rw * qy - rx * qz + ry * qw + rz * qx
    oz = rw * qz + rx * qy - ry * qx + rz * qw
    ow = rw * qw - rx * qx - ry * qy - rz * qz
    n = math.sqrt(ox * ox + oy * oy + oz * oz + ow * ow) or 1.0
    return ox / n, oy / n, oz / n, ow / n


def main():
    rospy.init_node("vrpn_flu_to_enu", anonymous=False)

    frame_id = rospy.get_param("~frame_id", "map")
    pose_in = rospy.get_param("~input_topic", "/tiltquad/pose")
    pose_out = rospy.get_param("~output_topic", "/vrpn_enu/pose")
    twist_in = rospy.get_param("~twist_input_topic", "/tiltquad/twist")
    twist_out = rospy.get_param("~twist_output_topic", "/vrpn_enu/twist")
    scale = float(rospy.get_param("~scale", 1.0))  # 1.0 if VRPN already in m; 0.001 for mm->m
    enable_twist = bool(rospy.get_param("~enable_twist", True))

    pose_pub = rospy.Publisher(pose_out, PoseStamped, queue_size=20)
    twist_pub = (
        rospy.Publisher(twist_out, TwistStamped, queue_size=20)
        if enable_twist
        else None
    )

    def pose_cb(msg):
        p = msg.pose.position
        o = msg.pose.orientation
        ex, ey, ez = flu_vec_to_enu(p.x, p.y, p.z, scale=scale)
        ox, oy, oz, ow = flu_quat_to_enu(o.x, o.y, o.z, o.w)
        out = PoseStamped()
        out.header = msg.header
        out.header.frame_id = frame_id
        out.pose.position.x = ex
        out.pose.position.y = ey
        out.pose.position.z = ez
        out.pose.orientation.x = ox
        out.pose.orientation.y = oy
        out.pose.orientation.z = oz
        out.pose.orientation.w = ow
        pose_pub.publish(out)

    def twist_cb(msg):
        lin = msg.twist.linear
        ang = msg.twist.angular
        vx, vy, vz = flu_vec_to_enu(lin.x, lin.y, lin.z, scale=scale)
        wx, wy, wz = flu_vec_to_enu(ang.x, ang.y, ang.z, scale=1.0)
        out = TwistStamped()
        out.header = msg.header
        out.header.frame_id = frame_id
        out.twist.linear.x = vx
        out.twist.linear.y = vy
        out.twist.linear.z = vz
        out.twist.angular.x = wx
        out.twist.angular.y = wy
        out.twist.angular.z = wz
        twist_pub.publish(out)

    rospy.Subscriber(pose_in, PoseStamped, pose_cb, queue_size=20)
    if enable_twist:
        rospy.Subscriber(twist_in, TwistStamped, twist_cb, queue_size=20)

    rospy.loginfo(
        "vrpn_flu_to_enu: %s -> %s (pose), twist=%s (%s -> %s), scale=%g",
        pose_in,
        pose_out,
        enable_twist,
        twist_in,
        twist_out,
        scale,
    )
    rospy.spin()


if __name__ == "__main__":
    main()
