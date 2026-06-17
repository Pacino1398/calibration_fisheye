简易通用双目相机标定工具

使用MEI模型(omni-radtan)标定双目鱼眼相机
kalibr方法，参考：https://github.com/ethz-asl/kalibr

📋 使用步骤
步骤1：准备数据集
运行：
python simple_calibrate.py
输入左右眼视频路径：
左相机视频路径：如 `video_example/stereo_20260204_190723_left.mp4`
右相机视频路径：如 `video_example/stereo_20260204_190723_right.mp4`
输出目录：如 `my_output`（默认为 `calibration_output`）
提取帧率：如 `4`（默认4fps，即每秒提取4帧）

程序会自动：
1. ✅ 提取视频帧到 `cam0/` 和 `cam1/`
2. ✅ 生成 `target.yaml`（标定板配置）
3. ✅ 生成 `create_bag.py`（ROS bag创建脚本）
4. ✅ 生成 `calibrate.bat`（一键标定脚本）

步骤2：运行标定
进入输出目录并运行标定（需要打开docker）：
cd my_output
.\calibrate.bat

等待10-20分钟，标定完成！

📁 输出文件结构

my_output/
├── cam0/                          # 左相机图像
│   ├── 0.png
│   ├── 233333333.png
│   └── ...
├── cam1/                          # 右相机图像
│   ├── 0.png
│   ├── 233333333.png
│   └── ...
├── target.yaml                    # 标定板配置
├── create_bag.py                  # ROS bag创建脚本
├── calibrate.bat                  # 标定执行脚本
├── calibration.bag                # ROS bag文件（运行后生成）
├── camchain-datacalibration.yaml  # ⭐ 标定参数（运行后生成）
└── results-cam-datacalibration.txt # 详细报告（运行后生成）

标定板参数
默认使用的标定板配置（如需修改，编辑 `target.yaml`）：
类型：AprilGrid
尺寸：6x6
标签大小：0.088米（88mm）
标签间距：0.3（30%）


📊 标定质量评估

标定完成后，查看 `results-cam-datacalibration.txt` 中的重投影误差：

 优秀 | < 0.5像素 高精度应用
 良好 | 0.5-1.0像素 大多数应用
 接受 | 1.0-2.0像素 一般应用
 较差 | > 2.0像素 建议重新标定


 ❓ 常见问题

 Q: 支持什么视频格式？
A: 支持OpenCV可读取的所有格式：mp4、avi、mov等

 Q: 视频必须同步吗？
A: 是的，左右视频必须同时录制且时间戳对齐

 Q: 可以用图像序列代替视频吗？
A: 暂不支持，推荐使用视频

 Q: 标定失败怎么办？
A: 检查：
1. 标定板是否清晰可见
2. 图像数量是否足够（建议>30张）
3. Docker是否正常运行



