import torch
import torch.nn as nn


class ImprovedTrajectoryCNN(nn.Module):
    """改进 1D CNN 轨迹预测模型。

    输入形状:  (batch, 4, 7)
    输出形状:  (batch, 12, 2)，表示未来 12 帧相对位移 dx, dy。

    如果你的 improved_cnn.pth 是用另一份 model.py 训练出来的，请优先使用训练时
    完全一致的模型定义替换本文件，否则权重维度可能无法完整匹配。
    """

    def __init__(self, input_channels=4, hidden_channels=128, pred_steps=12):
        super().__init__()
        self.pred_steps = pred_steps

        self.features = nn.Sequential(
            nn.Conv1d(input_channels, 64, kernel_size=3, padding=1),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            nn.Conv1d(64, hidden_channels, kernel_size=3, padding=1),
            nn.BatchNorm1d(hidden_channels),
            nn.ReLU(inplace=True),
            nn.Conv1d(hidden_channels, hidden_channels, kernel_size=3, padding=1),
            nn.BatchNorm1d(hidden_channels),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool1d(1),
        )

        self.regressor = nn.Sequential(
            nn.Flatten(),
            nn.Linear(hidden_channels, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.2),
            nn.Linear(128, pred_steps * 2),
        )

    def forward(self, x):
        x = self.features(x)
        x = self.regressor(x)
        return x.view(-1, self.pred_steps, 2)
