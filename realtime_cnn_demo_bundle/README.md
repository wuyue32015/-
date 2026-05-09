# 实时行人轨迹预测演示程序

这个文件夹是独立演示版，主程序会从当前目录加载下面 4 个文件：

```text
realtime_pedestrian_cnn_demo.py
model.py
MobileNetSSD_deploy.prototxt
MobileNetSSD_deploy.caffemodel
improved_cnn.pth
```

## 运行

先把模型文件放到本文件夹，然后运行：

```bash
python3 realtime_pedestrian_cnn_demo.py
```

如果摄像头不是 0 号：

```bash
python3 realtime_pedestrian_cnn_demo.py --camera 1
```

## 按键

```text
q 退出
r 重新锁定画面中央主要行人
```

## MobileNet-SSD 文件

可以运行：

```bash
python3 download_mobilenet_ssd.py
```

也可以手动下载并放到本目录：

```text
MobileNetSSD_deploy.prototxt
MobileNetSSD_deploy.caffemodel
```

## CNN 权重

`improved_cnn.pth` 必须是你训练好的轨迹预测权重。`model.py` 已提供一个可运行的
`ImprovedTrajectoryCNN` 定义；如果你的权重是用另一份模型结构训练的，请用训练时的
`model.py` 替换这里的文件。

## 训练 improved_cnn.pth

第一步，采集自己的轨迹数据：

```bash
python3 collect_trajectory_data.py --output trajectory_data.csv
```

摄像头窗口中保持自己在画面中央附近走动，建议至少采集 2 到 5 分钟。按键：

```text
q 结束采集
r 重新锁定自己
```

第二步，训练 CNN：

```bash
python3 train_improved_cnn.py --csv trajectory_data.csv --epochs 120
```

训练完成后会在本目录生成：

```text
improved_cnn.pth
```

然后再运行实时预测：

```bash
python3 realtime_pedestrian_cnn_demo.py
```

CSV 也可以自己准备，支持带表头的格式：

```text
track_id,frame,x,y
0,1,320.0,450.0
0,2,322.0,449.5
```

每个 `track_id` 至少需要连续 20 个点：前 8 个点作为历史输入，后 12 个点作为预测标签。
