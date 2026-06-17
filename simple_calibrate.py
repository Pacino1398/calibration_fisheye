#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简易通用双目相机标定工具
可以自由指定左右眼视频路径
"""

import cv2
import sys
from pathlib import Path
import shutil


def video_to_images(video_path, output_dir, frame_rate=4):
    """提取视频帧为图像序列"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"无法打开视频: {video_path}")
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_interval = int(fps / frame_rate)
    
    print(f"  处理: {Path(video_path).name}")
    print(f"    FPS: {fps:.1f}, 总帧数: {total_frames}")
    
    frame_count = 0
    saved_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_count % frame_interval == 0:
            timestamp = frame_count / fps
            timestamp_ns = int(timestamp * 1e9)
            img_path = output_path / f"{timestamp_ns}.png"
            cv2.imwrite(str(img_path), frame)
            saved_count += 1
        
        frame_count += 1
    
    cap.release()
    print(f"    提取 {saved_count} 帧")
    return saved_count


def create_dataset(left_video, right_video, output_dir, frame_rate=4):
    """创建Kalibr数据集"""
    
    print("\n" + "="*60)
    print("创建Kalibr标定数据集")
    print("="*60)
    print(f"左相机: {left_video}")
    print(f"右相机: {right_video}")
    print(f"输出目录: {output_dir}")
    print()
    
    # 检查视频文件
    left_path = Path(left_video)
    right_path = Path(right_video)
    
    if not left_path.exists():
        raise FileNotFoundError(f"左相机视频不存在: {left_video}")
    if not right_path.exists():
        raise FileNotFoundError(f"右相机视频不存在: {right_video}")
    
    # 创建输出目录
    output_path = Path(output_dir)
    if output_path.exists():
        print(f"警告: 输出目录已存在，将被删除")
        shutil.rmtree(output_path)
    output_path.mkdir(parents=True)
    
    # 提取图像
    print("\n[1/3] 提取图像...")
    left_count = video_to_images(left_video, output_path / 'cam0', frame_rate)
    right_count = video_to_images(right_video, output_path / 'cam1', frame_rate)
    
    if left_count != right_count:
        print(f"\n⚠️  警告: 图像数量不一致 (cam0={left_count}, cam1={right_count})")
    
    # 创建配置文件
    print("\n[2/3] 创建配置文件...")
    
    # target.yaml
    with open(output_path / 'target.yaml', 'w', encoding='utf-8') as f:
        f.write("""# AprilGrid标定板配置
target_type: 'aprilgrid'
tagCols: 6
tagRows: 6
tagSize: 0.088  # 米
tagSpacing: 0.3  # 间距比例
""")
    
    # create_bag.py
    with open(output_path / 'create_bag.py', 'w', encoding='utf-8') as f:
        f.write("""#!/usr/bin/env python
# -*- coding: utf-8 -*-
import rospy
import rosbag
import cv2
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import os
import glob

def create_bag():
    bag = rosbag.Bag('/data/calibration.bag', 'w')
    bridge = CvBridge()
    
    cam0_images = sorted(glob.glob('/data/cam0/*.png'))
    cam1_images = sorted(glob.glob('/data/cam1/*.png'))
    
    print("Creating rosbag...")
    print("  cam0: %d images" % len(cam0_images))
    print("  cam1: %d images" % len(cam1_images))
    
    for idx, img_path in enumerate(cam0_images):
        img_name = os.path.basename(img_path)
        timestamp_ns = int(os.path.splitext(img_name)[0])
        timestamp = rospy.Time.from_sec(timestamp_ns / 1e9)
        
        cv_image = cv2.imread(img_path)
        msg = bridge.cv2_to_imgmsg(cv_image, encoding="bgr8")
        msg.header.stamp = timestamp
        msg.header.frame_id = "cam0"
        
        bag.write('/cam0/image_raw', msg, timestamp)
        
        if (idx + 1) % 50 == 0:
            print("  cam0: %d/%d" % (idx+1, len(cam0_images)))
    
    for idx, img_path in enumerate(cam1_images):
        img_name = os.path.basename(img_path)
        timestamp_ns = int(os.path.splitext(img_name)[0])
        timestamp = rospy.Time.from_sec(timestamp_ns / 1e9)
        
        cv_image = cv2.imread(img_path)
        msg = bridge.cv2_to_imgmsg(cv_image, encoding="bgr8")
        msg.header.stamp = timestamp
        msg.header.frame_id = "cam1"
        
        bag.write('/cam1/image_raw', msg, timestamp)
        
        if (idx + 1) % 50 == 0:
            print("  cam1: %d/%d" % (idx+1, len(cam1_images)))
    
    bag.close()
    print("\\nRosbag created: /data/calibration.bag")

if __name__ == '__main__':
    create_bag()
""")
    
    print("  ✓ target.yaml")
    print("  ✓ create_bag.py")
    
    # 创建标定脚本
    print("\n[3/3] 创建标定脚本...")
    
    with open(output_path / 'calibrate.bat', 'w', encoding='utf-8') as f:
        f.write("""@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ============================================================
echo  双目鱼眼相机标定
echo ============================================================
echo.

echo [检查] 检查Docker状态...
docker info >nul 2>&1
if not errorlevel 1 (
    echo [OK] Docker正在运行
    echo.
    goto docker_ready
)

echo [提示] Docker未运行，正在启动...
start "" "C:\\Program Files\\Docker\\Docker\\Docker Desktop.exe"
echo 等待Docker启动（约20-30秒）...
echo.

set /a count=0
:wait_loop
timeout /t 5 /nobreak >nul
docker info >nul 2>&1
if not errorlevel 1 (
    echo [OK] Docker已就绪
    echo.
    goto docker_ready
)
set /a count+=1
echo   [!count!/24] 启动中...
if !count! LSS 24 goto wait_loop
echo [错误] Docker启动超时
pause
exit /b 1

:docker_ready

echo [1/2] 创建Rosbag...
docker run --rm -v "%~dp0:/data" stereolabs/kalibr:kinetic python /data/create_bag.py
if errorlevel 1 (
    echo [错误] Rosbag创建失败
    pause
    exit /b 1
)

echo.
echo [2/2] 运行Kalibr标定...
echo 使用MEI模型(omni-radtan)标定双目鱼眼相机
echo 预计需要10-20分钟...
echo.

docker run --rm -v "%~dp0:/data" -w /data stereolabs/kalibr:kinetic sh -c "kalibr_calibrate_cameras --bag /data/calibration.bag --target /data/target.yaml --models omni-radtan omni-radtan --topics /cam0/image_raw /cam1/image_raw --dont-show-report 2>&1 || true"

echo.
if exist camchain-datacalibration.yaml (
    echo ============================================================
    echo  标定成功！
    echo ============================================================
    echo.
    echo 标定结果:
    echo   - camchain-datacalibration.yaml  (标定参数)
    echo   - results-cam-datacalibration.txt  (详细报告)
    echo.
) else (
    echo [失败] 未生成标定文件
)
echo.
pause
""")
    
    print("  ✓ calibrate.bat")
    
    print("\n" + "="*60)
    print("数据集创建完成！")
    print("="*60)
    print(f"输出目录: {output_path.absolute()}")
    print(f"  cam0/: {left_count} 张")
    print(f"  cam1/: {right_count} 张")
    print()
    print("下一步:")
    print(f"  cd {output_path.name}")
    print(f"  .\\calibrate.bat")
    print()


def main():
    """主函数"""
    print("="*60)
    print("简易通用双目相机标定工具")
    print("="*60)
    print()
    
    # 获取用户输入
    print("请输入视频路径（支持绝对路径或相对路径）")
    print()
    
    left_video = input("左相机视频路径: ").strip().strip('"')
    right_video = input("右相机视频路径: ").strip().strip('"')
    
    # 默认输出目录
    default_output = "calibration_output"
    output_dir = input(f"输出目录 [默认: {default_output}]: ").strip() or default_output
    
    # 帧率设置
    frame_rate_str = input("提取帧率 [默认: 4fps]: ").strip()
    frame_rate = int(frame_rate_str) if frame_rate_str else 4
    
    print()
    
    try:
        create_dataset(left_video, right_video, output_dir, frame_rate)
        print("✓ 成功！现在可以运行标定了")
        return 0
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    try:
        exit_code = main()
        print()
        input("按Enter键退出...")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n操作已取消")
        sys.exit(1)

