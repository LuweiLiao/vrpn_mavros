#!/usr/bin/env python3
"""Convert Motive/VRPN FLU+mm pose to MAVROS ENU+m PoseStamped.

Input frame (typical Motive setup):
  X forward, Y left, Z up, units millimeters

MAVROS /mavros/vision_pose/pose expects:
  ENU (East-North-Up), units meters
  MAVROS then converts ENU -> NED for ArduPilot VISION_POSITION_ESTIMATE

FLU -> ENU (treat mocap +X as North):
  east  = -y_flu
  north =  x_flu
  up    =  z_flu
"""
from __future__ import print_function

import math

import rospy
from geometry_msgs.msg import PoseStamped


def flu_to_enu(px, py, pz, qx, qy, qz, qw, scale=0.001):
    """FLU position/orientation -> ENU. scale converts input units to meters (0.001 for mm)."""
    ex = -py * scale
    ey = px * scale
    ez = pz * scale

    # q_enu = q_rotz(+90deg) * q_flu
    s = math.sin(math.pi / 4.0)
    c = math.cos(math.pi / 4.0)
    rx, ry, rz, rw = 0.0, 0.0, s, c

    ox = rw * qx + rx * qw + ry * qz - rz * qy
    oy = rw * qy - rx * qz + ry * qw + rz * qx
    oz = rw * qz + rx * qy - ry * qx + rz * qw
    ow = rw * qw - rx * qx - ry * qy - rz * qz

    n = math.sqrt(ox * ox + oy * oy + oz * oz + ow * ow) or 1.0
    return ex, ey, ez, ox / n, oy / n, oz / n, ow / n


def main():
    rospy.init_node("vrpn_flu_to_enu", anonymous=False)

    frame_id = rospy.get_param("~frame_id", "map")
    in_topic = rospy.get_param("~input_topic", "/tiltquad/pose")
    out_topic = rospy.get_param("~output_topic", "/vrpn_enu/pose")
    scale = float(rospy.get_param("~scale", 0.001))  # mm -> m

    pub = rospy.Publisher(out_topic, PoseStamped, queue_size=20)

    def cb(msg):
        p = msg.pose.position
        o = msg.pose.orientation
        ex, ey, ez, ox, oy, oz, ow = flu_to_enu(
            p.x, p.y, p.z, o.x, o.y, o.z, o.w, scale=scale
        )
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
        pub.publish(out)

    rospy.Subscriber(in_topic, PoseStamped, cb, queue_size=20)
    rospy.loginfo(
        "vrpn_flu_to_enu ready: %s (FLU, scale=%g) -> %s (ENU+m)",
        in_topic,
        scale,
        out_topic,
    )
    rospy.spin()


if __name__ == "__main__":
    main()
