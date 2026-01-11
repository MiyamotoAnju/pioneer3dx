//#include "/opt/ros/kinetic/include/ros/ros.h"
#include <ros/ros.h>
//#include "/opt/ros/kinetic/include/geometry_msgs/Twist.h"
#include <geometry_msgs/Twist.h>
//#include "/opt/ros/kinetic/include/sensor_msgs/Joy.h"
#include <sensor_msgs/Joy.h>

//#include "/opt/ros/kinetic/include/tf/tf.h"
#include <tf/tf.h>

//#include "/opt/ros/kinetic/include/geometry_msgs/Pose.h"
#include <geometry_msgs/Pose.h>
//#include "/opt/ros/kinetic/include/nav_msgs/Odometry.h"
#include <nav_msgs/Odometry.h>
#include "cmath"

#include <iostream> //標準入出力
#include <sys/socket.h> //アドレスドメイン
#include <sys/types.h> //ソケットタイプ
#include <arpa/inet.h> //バイトオーダの変換に利用
#include <unistd.h> //close()に利用
#include <string> //string型
#include <cstring> //string型

#define TURN_DECAY_CONST 1//0.5 //旋回時の速度の係数

float gain = 0.5;
bool Locking_flag = false;//true;
bool lockgain_flag = true;
float x_vel,w_vel,joy_line,joy_ang = 0.0;
char buffer[50];
char buffer2[150];

geometry_msgs::Twist cmd_vel;

void chatterCallback(const nav_msgs::Odometry::ConstPtr& msg)
{
	ROS_INFO("Seq: [%d]", msg->header.seq);
	ROS_INFO("Position-> x: [%f], y: [%f], z: [%f]", msg->pose.pose.position.x,msg->pose.pose.position.y, msg->pose.pose.position.z);
	ROS_INFO("Orientation-> x: [%f], y: [%f], z: [%f], w: [%f]", msg->pose.pose.orientation.x, msg->pose.pose.orientation.y, msg->pose.pose.orientation.z, msg->pose.pose.orientation.w);
	ROS_INFO("Vel-> Linear: [%f], Angular: [%f]", msg->twist.twist.linear.x,msg->twist.twist.angular.z);
	sprintf(buffer2, 
	"Position  x: %+5.2f  y: %+5.2f  z: %+5.2f  Orientation  x: %+5.2f  y: %+5.2f  z: %+5.2f  w: %+5.2f  Vel  Linear: %+5.2f  Angular: %+5.2f  Gain: %+5.2f  ", msg->pose.pose.position.x,msg->pose.pose.position.y, msg->pose.pose.position.z, msg->pose.pose.orientation.x, msg->pose.pose.orientation.y, msg->pose.pose.orientation.z, msg->pose.pose.orientation.w, msg->twist.twist.linear.x,msg->twist.twist.angular.z, gain);
}

int main(int argc, char **argv)
{
	//ソケットの生成
	int sockfd = socket(AF_INET, SOCK_STREAM, 0); //アドレスドメイン, ソケットタイプ, プロトコル
	if(sockfd < 0) //エラー処理
	{
		std::cout << "Error socket:" << std::strerror(errno); //標準出力
		exit(1); //異常終了
	}

	//アドレスの生成
	struct sockaddr_in addr; //接続先の情報用の構造体(ipv4)
	memset(&addr, 0, sizeof(struct sockaddr_in)); //memsetで初期化
	addr.sin_family = AF_INET; //アドレスファミリ(ipv4)
	addr.sin_port = htons(8080); //ポート番号,htons()関数は16bitホストバイトオーダーをネットワークバイトオーダーに変換
	addr.sin_addr.s_addr = inet_addr("0.0.0.0"); //IPアドレス,inet_addr()関数はアドレスの翻訳

	//ソケット登録
	if(bind(sockfd, (struct sockaddr *)&addr, sizeof(addr)) < 0) //ソケット, アドレスポインタ, アドレスサイズ //エラー処理
	{
		std::cout << "Error bind:" << std::strerror(errno); //標準出力
		exit(1); //異常終了
	}

	//受信待ち
	if(listen(sockfd,SOMAXCONN) < 0) //ソケット, キューの最大長 //エラー処理
	{
		std::cout << "Error listen:" << std::strerror(errno); //標準出力
		close(sockfd); //ソケットクローズ
		exit(1); //異常終了
	}

	//接続待ち
	struct sockaddr_in get_addr; //接続相手のソケットアドレス
	socklen_t len = sizeof(struct sockaddr_in); //接続相手のアドレスサイズ
	int connect = 0;
	connect = accept(sockfd, (struct sockaddr *)&get_addr, &len); //接続待ちソケット, 接続相手のソケットアドレスポインタ, 接続相手のアドレスサイズ

	if(connect < 0) //エラー処理
	{
		std::cout << "Error accept:" << std::strerror(errno); //標準出力
		exit(1); //異常終了
	}

	//Setting ROS & chatterCallback
	ros::init(argc, argv, "basic_twist_publisher");
	ros::NodeHandle n;

	//publish
	ros::Publisher cmd_pub = n.advertise<geometry_msgs::Twist>("cmd_vel", 1000);

	//subscriibe
	//ros::Subscriber joy_sub   = n.subscribe("joy", 10, joy_callback);
	ros::Subscriber sub = n.subscribe("/RosAria/pose",1000, chatterCallback);

	ros::Rate loop_rate(100);
	
	sprintf(buffer2, "Position  x: +0.00  y: +0.00  z: +0.00  Orientation  x: +0.00  y: +0.00  z: +0.00  w: +0.00  Vel  Linear: +0.00  Angular: +0.00  Gain: +0.00  ");

	while (ros::ok())
  	{
		x_vel = w_vel = 0;
		cmd_vel.linear.x = x_vel;
		cmd_vel.angular.z = w_vel;

		if (Locking_flag != true)
    	{
			//受信
			char my_str[16]; //受信用データ格納用
			//recv(connect, my_str, 16, 0); //受信
			recv(connect, my_str, 1, 0); //受信
			std::cout << my_str << std::endl; //標準出力

			//送信
			//send(connect, my_str, 12, 0); //送信
			//send(connect, "Server received ", 16, 0); //送信
			//std::cout << my_str << std::endl; //標準出力

			if (my_str[0] == 'w')
			{
				x_vel = gain * 1;
				cmd_vel.linear.x = x_vel;
			}
			else if (my_str[0] == 'q')
			{
				x_vel = gain * 1;
				w_vel = gain * 0.5;
				cmd_vel.linear.x = x_vel;
				cmd_vel.angular.z = w_vel;
			}
			else if (my_str[0] == 'e')
			{
				x_vel = gain * 1;
				w_vel = gain * -0.5;
				cmd_vel.linear.x = x_vel;
				cmd_vel.angular.z = w_vel;
			}
			else if (my_str[0] == 's')
			{
				x_vel = gain * -1;
				cmd_vel.linear.x = x_vel;
			}
			else if (my_str[0] == 'a')
			{
				w_vel = gain * 1;
				cmd_vel.angular.z = w_vel;
			}
			else if (my_str[0] == 'd')
			{
				w_vel = gain * -1;
				cmd_vel.angular.z = w_vel;
			}
			else if (my_str[0] == 'x')
			{
				x_vel = gain * -1;
				cmd_vel.linear.x = x_vel;
			}
			else if (my_str[0] == 'z')
			{
				x_vel = gain * -1;
				w_vel = gain * -0.5;
				cmd_vel.linear.x = x_vel;
				cmd_vel.angular.z = w_vel;
			}
			else if (my_str[0] == 'c')
			{
				x_vel = gain * -1;
				w_vel = gain * 0.5;
				cmd_vel.linear.x = x_vel;
				cmd_vel.angular.z = w_vel;
			}
			else if (my_str[0] == 'l')
			{
				if (lockgain_flag == true)
				{
					lockgain_flag = false;
				}
				else
				{
					lockgain_flag = true;
				}
			}
			else if (my_str[0] == 'f')
			{
				if (lockgain_flag == false)
				{
					gain += 0.05;
				}
				else
				{
					//Do anything
				}
			}
			else if (my_str[0] == 'v')
			{
				if (lockgain_flag == false)
				{
					if (gain>=0.05)
					{
						gain -= 0.05;
					}
					else
					{
						gain = 0;
					}
				}
				else
				{
					//Do anything
				}
			}

			//sprintf(buffer, "x_vel: %+2.2f  w_vel: %+2.2f  gain: %+2.2f  ", x_vel, w_vel, gain);
			//send(connect, buffer, strlen(buffer), 0); //送信
			
			if (connect > 0)
			{
				send(connect, buffer2, strlen(buffer2), 0); //送信
			}
			memset(my_str, '\0', sizeof(my_str)); //clear my_str
    	}

		cmd_pub.publish(cmd_vel);
		ros::spinOnce();
		loop_rate.sleep();
	}
	//ソケットクローズ
	close(connect);
	close(sockfd);
	return 0;
}
