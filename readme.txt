使用方法：（需要打开docker）
运行：
python simple_calibrate.py
输入左右眼视频路径：
左相机视频路径：如 `video_example/stereo_20260204_190723_left.mp4`
右相机视频路径：如 `video_example/stereo_20260204_190723_right.mp4`
输出目录：如 `my_output`（默认为 `calibration_output`）
提取帧率：如 `4`（默认4fps，即每秒提取4帧）

然后进入输出目录运行 ./calibrate.bat

PS:已生成的calibration_out文件所使用的标定板是AprilGrid 
Apriltag 6*6tags. size=8.8cm and spacing=2.64cm