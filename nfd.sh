#!/bin/bash
cd /home/nyamo/catkin_ws; source devel/setup.bash; echo 'pikapikapikachu' | sudo -S chmod 777 /dev/ttyUSB0; roscore & sleep 1 && gnome-terminal -- bash -c "source devel/setup.bash; rosparam set joy_node/dev "/dev/input/js1"; roslaunch delivery_navigation manual_control.launch; bash"
