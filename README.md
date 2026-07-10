# vrpn_mavros

ROS Noetic package: Motive/VRPN motion-capture → MAVROS → ArduPilot.

## Data flow

```text
VRPN tracker (FLU, mm)
  → /<tracker>/pose
  → vrpn_flu_to_enu  (FLU+mm → ENU+m)
  → /vrpn_enu/pose
  → /mavros/vision_pose/pose   (or /mavros/mocap/pose)
  → MAVLink VISION_POSITION_ESTIMATE
  → ArduPilot (e.g. DroneBridge UDP 14550)
```

## Coordinate conversion

| | VRPN (Motive) | MAVROS input |
|--|---------------|--------------|
| Axes | X forward, Y left, Z up (FLU) | East-North-Up (ENU) |
| Unit | millimeters | meters |

Mapping (mocap +X treated as North):

- east  = −Y_flu / 1000
- north =  X_flu / 1000
- up    =  Z_flu / 1000

Orientation is rotated +90° about Z to match. MAVROS converts ENU → NED for the FCU.

## Dependencies

```bash
sudo apt install -y \
  ros-noetic-vrpn-client-ros \
  ros-noetic-mavros \
  ros-noetic-mavros-extras \
  geographiclib-tools

# one-time geoid dataset for MAVROS
sudo /opt/ros/noetic/lib/mavros/install_geographiclib_datasets.sh
```

## Build

Put this package in a catkin workspace `src/`, then:

```bash
cd ~/catkin_ws
catkin build vrpn_mavros   # or: catkin_make
source devel/setup.bash
```

## Run

```bash
roslaunch vrpn_mavros vrpn_to_mavros.launch \
  vrpn_server:=192.168.43.5 \
  tracker:=tiltquad \
  fcu_url:=udp://:14551@192.168.43.9:14550
```

TCP fallback (slower):

```bash
roslaunch vrpn_mavros vrpn_to_mavros.launch \
  fcu_url:=tcp://192.168.43.9:5760@
```

Use ATT_POS_MOCAP instead of vision_pose:

```bash
roslaunch vrpn_mavros vrpn_to_mavros.launch use_mocap:=true
```

## Check

```bash
rostopic hz /tiltquad/pose
rostopic hz /vrpn_enu/pose
rostopic hz /mavros/vision_pose/pose
rostopic echo /mavros/state   # connected: True
```

## Launch args

| Arg | Default | Meaning |
|-----|---------|---------|
| `vrpn_server` | `192.168.43.5` | VRPN host |
| `vrpn_port` | `3883` | VRPN port |
| `tracker` | `tiltquad` | Rigid-body name |
| `fcu_url` | `udp://:14551@192.168.43.9:14550` | MAVROS FCU URL |
| `scale` | `0.001` | Unit scale (mm→m) |
| `use_mocap` | `false` | `true` → `/mavros/mocap/pose` |
| `frame_id` | `map` | Output frame id |

## License

MIT
