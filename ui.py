import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets

import tracker
from detector_CPU import Detector


PROJECT_DIR = Path(__file__).resolve().parent
USER_DIR = PROJECT_DIR / "user"
VIDEO_DIR = PROJECT_DIR / "video"

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "True")
os.chdir(PROJECT_DIR)

APP_STYLE = """
QWidget {
    color: #111827;
    font-family: "PingFang SC", "Helvetica Neue", Arial, sans-serif;
    font-size: 14px;
}
QMainWindow {
    background: #f4f6f8;
}
#HeaderTitle {
    font-size: 24px;
    font-weight: 700;
}
#HeaderSubTitle, #MetaLabel, #StatusLabel {
    color: #5b6472;
}
#VideoPanel {
    background: #111827;
    border-radius: 8px;
}
#VideoSurface {
    background: #0b1020;
    border-radius: 6px;
    color: #aab3c2;
    font-size: 18px;
}
#ControlBar {
    background: #ffffff;
    border: 1px solid #dfe3ea;
    border-radius: 8px;
}
QPushButton {
    min-height: 38px;
    padding: 0 16px;
    border-radius: 6px;
    border: 1px solid #cfd6e0;
    background: #ffffff;
    color: #18212f;
}
QPushButton:hover {
    background: #f1f5f9;
}
QPushButton:disabled {
    background: #e5e7eb;
    color: #8b95a3;
}
QPushButton#PrimaryButton {
    background: #2563eb;
    border-color: #2563eb;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover {
    background: #1d4ed8;
}
QPushButton#DangerButton {
    background: #ffffff;
    border-color: #f0b4b4;
    color: #b42318;
}
QLineEdit {
    min-height: 38px;
    border: 1px solid #cfd6e0;
    border-radius: 6px;
    padding: 0 12px;
    background: #ffffff;
}
QLineEdit:focus {
    border-color: #2563eb;
}
QDialog {
    background: #f7f8fb;
}
"""


class VideoLabel(QtWidgets.QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._frame_image = None
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.setMinimumSize(640, 360)
        self.setObjectName("VideoSurface")

    def set_frame(self, image):
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        rgb = np.ascontiguousarray(rgb)
        height, width, channels = rgb.shape
        qimage = QtGui.QImage(
            rgb.data,
            width,
            height,
            channels * width,
            QtGui.QImage.Format_RGB888,
        ).copy()
        self._frame_image = qimage
        self._refresh_pixmap()

    def clear_frame(self, text="等待选择视频"):
        self._frame_image = None
        self.clear()
        self.setText(text)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh_pixmap()

    def _refresh_pixmap(self):
        if self._frame_image is None:
            return
        pixmap = QtGui.QPixmap.fromImage(self._frame_image)
        self.setPixmap(
            pixmap.scaled(
                self.size(),
                QtCore.Qt.KeepAspectRatio,
                QtCore.Qt.SmoothTransformation,
            )
        )


def _ensure_track_slot(pointlist, track_id):
    while track_id >= len(pointlist):
        pointlist.append([])


def draw_bboxes(image, bboxes, line_thickness, pointlist, blue):
    line_thickness = line_thickness or round(
        0.002 * (image.shape[0] + image.shape[1]) * 0.5
    ) + 1
    point_radius = 4
    list_pts = []

    for (x1, y1, x2, y2, cls_id, pos_id) in bboxes:
        track_id = int(pos_id)
        _ensure_track_slot(pointlist, track_id)

        check_point_x = int(x1)
        check_point_y = int(y1 + ((y2 - y1) * 0.6))
        center_x = int((x1 + x2) / 2)
        center_y = int((y1 + y2) / 2)

        pointlist[track_id].append([center_x, center_y])
        blue.append([center_x, center_y])

        list_pts.append([check_point_x - point_radius, check_point_y - point_radius])
        list_pts.append([check_point_x - point_radius, check_point_y + point_radius])
        list_pts.append([check_point_x + point_radius, check_point_y + point_radius])
        list_pts.append([check_point_x + point_radius, check_point_y - point_radius])
        list_pts.clear()

    return image, pointlist, blue


def draw_cross(img, x, y, color):
    cv2.line(img, (x - 5, y + 5), (x + 5, y - 5), color, 3)
    cv2.line(img, (x - 5, y - 5), (x + 5, y + 5), color, 3)
    return img


def det_yolov7(video_source, frame_callback, status_callback=None, should_stop=None):
    def emit_status(message):
        if status_callback:
            status_callback(message)

    emit_status("正在加载检测模型")
    detector = Detector()
    tracker.reset_tracker()

    source = 0 if str(video_source) == "0" else str(video_source)
    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        raise RuntimeError("视频无法打开，请换用 mp4/mov 文件或检查文件路径")

    pointlist = [[] for _ in range(100)]
    pointcopy = [[] for _ in range(100)]
    count = 0
    predict_mode = False
    blue = []
    green = []

    emit_status("正在预测")
    try:
        while True:
            if should_stop and should_stop():
                emit_status("已停止")
                break

            ok, im = capture.read()
            if not ok or im is None:
                emit_status("预测完成")
                break

            count += 1
            im = cv2.resize(im, (960, 540))
            output_image_frame = im
            bboxes = detector.detect(im)

            if len(bboxes) > 0:
                list_bboxs = tracker.update(bboxes, im)
                output_image_frame, pointlist, blue = draw_bboxes(
                    im, list_bboxs, line_thickness=1, pointlist=pointlist, blue=blue
                )

                if predict_mode:
                    for point in green:
                        cv2.circle(im, (point[0], point[1]), 3, [0, 255, 0], -1)

                for points in pointlist:
                    if not points:
                        continue
                    for index, point in enumerate(points):
                        color = [0, 0, 255] if predict_mode else [255, 0, 0]
                        cv2.circle(im, (point[0], point[1]), 3, color, -1)
                        if index == len(points) - 1:
                            im = draw_cross(im, point[0], point[1], color)

                for points in pointcopy:
                    for point in points:
                        cv2.circle(im, (point[0], point[1]), 3, (255, 0, 0), -1)

                if count > 50:
                    predict_mode = True
                    count = 0
                    green = []

                    for frame_index in range(50):
                        if should_stop and should_stop():
                            break
                        for points in pointlist:
                            if not points or frame_index >= len(points):
                                continue

                            delta_x = points[-1][0] - points[0][0]
                            delta_y = points[-1][1] - points[0][1]
                            if delta_y < -50 or delta_y > 50:
                                delta_y = int(delta_y * 1.2)
                            elif delta_y != 0:
                                delta_y = int(delta_y * 1.1)

                            predicted = [
                                points[frame_index][0] + delta_x,
                                points[frame_index][1] + delta_y,
                            ]
                            green.append(predicted)
                            cv2.circle(im, (predicted[0], predicted[1]), 3, (0, 255, 0), -1)

                        frame_callback(im.copy())

                    pointcopy = [points.copy() for points in pointlist]
                    pointlist = [[] for _ in range(max(100, len(pointlist)))]

            frame_callback(output_image_frame.copy())
    finally:
        capture.release()
        cv2.destroyAllWindows()


class PredictionThread(QtCore.QThread):
    frame_ready = QtCore.pyqtSignal(object)
    status_changed = QtCore.pyqtSignal(str)
    failed = QtCore.pyqtSignal(str)
    processing_finished = QtCore.pyqtSignal()

    def __init__(self, video_path, parent=None):
        super().__init__(parent)
        self.video_path = video_path
        self._stop_requested = False

    def stop(self):
        self._stop_requested = True

    def run(self):
        try:
            det_yolov7(
                self.video_path,
                frame_callback=self.frame_ready.emit,
                status_callback=self.status_changed.emit,
                should_stop=lambda: self._stop_requested,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.processing_finished.emit()


class CloseEventFilter(QtCore.QObject):
    def __init__(self, ui):
        super().__init__(ui.window)
        self.ui = ui

    def eventFilter(self, obj, event):
        if event.type() == QtCore.QEvent.Close:
            self.ui._shutdown(wait_ms=1500)
        return super().eventFilter(obj, event)


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        self.window = MainWindow
        self.filepath = None
        self.thread_1 = None

        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1180, 820)
        MainWindow.setMinimumSize(980, 680)
        MainWindow.setWindowTitle("基于改进CNN和OpenCV的行人轨迹实时预测系统")
        MainWindow.setStyleSheet(APP_STYLE)

        self.centralwidget = QtWidgets.QWidget(MainWindow)
        root_layout = QtWidgets.QVBoxLayout(self.centralwidget)
        root_layout.setContentsMargins(28, 24, 28, 24)
        root_layout.setSpacing(18)

        header_layout = QtWidgets.QHBoxLayout()
        title_group = QtWidgets.QVBoxLayout()
        self.titleLabel = QtWidgets.QLabel("行人轨迹实时预测系统")
        self.titleLabel.setObjectName("HeaderTitle")
        self.subTitleLabel = QtWidgets.QLabel("改进 CNN + OpenCV + DeepSORT")
        self.subTitleLabel.setObjectName("HeaderSubTitle")
        title_group.addWidget(self.titleLabel)
        title_group.addWidget(self.subTitleLabel)
        header_layout.addLayout(title_group)
        header_layout.addStretch(1)

        self.fileLabel = QtWidgets.QLabel("未选择视频")
        self.fileLabel.setObjectName("MetaLabel")
        self.fileLabel.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        header_layout.addWidget(self.fileLabel)
        root_layout.addLayout(header_layout)

        self.videoPanel = QtWidgets.QFrame(self.centralwidget)
        self.videoPanel.setObjectName("VideoPanel")
        video_layout = QtWidgets.QVBoxLayout(self.videoPanel)
        video_layout.setContentsMargins(12, 12, 12, 12)
        self.label_2 = VideoLabel("等待选择视频", self.videoPanel)
        video_layout.addWidget(self.label_2)
        root_layout.addWidget(self.videoPanel, 1)

        self.controlBar = QtWidgets.QFrame(self.centralwidget)
        self.controlBar.setObjectName("ControlBar")
        control_layout = QtWidgets.QHBoxLayout(self.controlBar)
        control_layout.setContentsMargins(14, 12, 14, 12)
        control_layout.setSpacing(12)

        style = MainWindow.style()
        self.pushButton = QtWidgets.QPushButton("选择文件")
        self.pushButton.setIcon(style.standardIcon(QtWidgets.QStyle.SP_DialogOpenButton))
        self.pushButton.setToolTip("选择视频文件")

        self.pushButton_3 = QtWidgets.QPushButton("开启预测")
        self.pushButton_3.setObjectName("PrimaryButton")
        self.pushButton_3.setIcon(style.standardIcon(QtWidgets.QStyle.SP_MediaPlay))
        self.pushButton_3.setToolTip("开始轨迹预测")
        self.pushButton_3.setEnabled(False)

        self.stopButton = QtWidgets.QPushButton("停止")
        self.stopButton.setIcon(style.standardIcon(QtWidgets.QStyle.SP_MediaStop))
        self.stopButton.setToolTip("停止当前预测")
        self.stopButton.setEnabled(False)

        self.pushButton_2 = QtWidgets.QPushButton("退出系统")
        self.pushButton_2.setObjectName("DangerButton")
        self.pushButton_2.setIcon(style.standardIcon(QtWidgets.QStyle.SP_DialogCloseButton))

        control_layout.addWidget(self.pushButton)
        control_layout.addWidget(self.pushButton_3)
        control_layout.addWidget(self.stopButton)
        control_layout.addStretch(1)

        self.statusLabel = QtWidgets.QLabel("就绪")
        self.statusLabel.setObjectName("StatusLabel")
        control_layout.addWidget(self.statusLabel)
        control_layout.addWidget(self.pushButton_2)
        root_layout.addWidget(self.controlBar)

        MainWindow.setCentralWidget(self.centralwidget)
        self._close_filter = CloseEventFilter(self)
        MainWindow.installEventFilter(self._close_filter)
        self.retranslateUi(MainWindow)

    def retranslateUi(self, MainWindow):
        self.pushButton.clicked.connect(self.openfile)
        self.pushButton_3.clicked.connect(self.click_1)
        self.stopButton.clicked.connect(self.stop_prediction)
        self.pushButton_2.clicked.connect(self.handleCalc2)

    def openfile(self):
        start_dir = str(VIDEO_DIR if VIDEO_DIR.exists() else PROJECT_DIR)
        filepath, _ = QtWidgets.QFileDialog.getOpenFileName(
            self.window,
            "选择视频文件",
            start_dir,
            "视频文件 (*.mp4 *.avi *.mov *.m4v);;所有文件 (*)",
        )
        if not filepath:
            return

        self.filepath = Path(filepath)
        self.fileLabel.setText(self.filepath.name)
        self.pushButton_3.setEnabled(True)
        self.statusLabel.setText("已选择视频")
        self._preview_video(self.filepath)

    def _preview_video(self, filepath):
        cap = cv2.VideoCapture(str(filepath))
        if not cap.isOpened():
            self.label_2.clear_frame("视频无法预览")
            self.statusLabel.setText("视频无法打开")
            return

        ok, frame = cap.read()
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        cap.release()

        if ok and frame is not None:
            self.showimg(frame)

        duration = frame_count / fps if fps else 0
        if width and height:
            self.statusLabel.setText(
                f"{width}x{height}  {fps:.1f}fps  {duration:.1f}s"
            )

    def showimg(self, img):
        self.label_2.set_frame(img)

    def click_1(self):
        if self.thread_1 and self.thread_1.isRunning():
            return

        if not self.filepath:
            QtWidgets.QMessageBox.warning(self.window, "提示", "请先选择视频文件")
            return

        self.thread_1 = PredictionThread(str(self.filepath), self.window)
        self.thread_1.frame_ready.connect(self.showimg)
        self.thread_1.status_changed.connect(self.statusLabel.setText)
        self.thread_1.failed.connect(self._show_error)
        self.thread_1.processing_finished.connect(self._prediction_finished)

        self.pushButton.setEnabled(False)
        self.pushButton_3.setEnabled(False)
        self.stopButton.setEnabled(True)
        self.statusLabel.setText("正在启动")
        self.thread_1.start()

    def stop_prediction(self):
        if self.thread_1 and self.thread_1.isRunning():
            self.statusLabel.setText("正在停止")
            self.thread_1.stop()
            self.stopButton.setEnabled(False)

    def _prediction_finished(self):
        self.pushButton.setEnabled(True)
        self.pushButton_3.setEnabled(self.filepath is not None)
        self.stopButton.setEnabled(False)

    def _show_error(self, message):
        self.statusLabel.setText("运行出错")
        QtWidgets.QMessageBox.critical(self.window, "运行出错", message)

    def handleCalc2(self):
        self._shutdown(wait_ms=1500)
        QtWidgets.QApplication.quit()

    def _shutdown(self, wait_ms=0):
        if self.thread_1 and self.thread_1.isRunning():
            self.thread_1.stop()
            if wait_ms:
                self.thread_1.wait(wait_ms)


class LoginDialog(QtWidgets.QDialog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setWindowTitle("登录")
        self.resize(520, 420)
        self.setMinimumSize(480, 380)
        self.setStyleSheet(APP_STYLE)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(44, 36, 44, 36)
        root.setSpacing(18)

        title = QtWidgets.QLabel("行人轨迹实时预测系统")
        title.setObjectName("HeaderTitle")
        title.setAlignment(QtCore.Qt.AlignCenter)

        subtitle = QtWidgets.QLabel("用户登录")
        subtitle.setObjectName("HeaderSubTitle")
        subtitle.setAlignment(QtCore.Qt.AlignCenter)

        self.nameEd1 = QtWidgets.QLineEdit(self)
        self.nameEd1.setPlaceholderText("账号")

        self.nameEd3 = QtWidgets.QLineEdit(self)
        self.nameEd3.setPlaceholderText("密码")
        self.nameEd3.setEchoMode(QtWidgets.QLineEdit.Password)

        self.messageLabel = QtWidgets.QLabel("")
        self.messageLabel.setObjectName("StatusLabel")
        self.messageLabel.setAlignment(QtCore.Qt.AlignCenter)

        self.btnOK = QtWidgets.QPushButton("登录")
        self.btnOK.setObjectName("PrimaryButton")
        self.btnCancel = QtWidgets.QPushButton("注册")

        button_layout = QtWidgets.QHBoxLayout()
        button_layout.setSpacing(12)
        button_layout.addWidget(self.btnOK)
        button_layout.addWidget(self.btnCancel)

        root.addStretch(1)
        root.addWidget(title)
        root.addWidget(subtitle)
        root.addSpacing(8)
        root.addWidget(self.nameEd1)
        root.addWidget(self.nameEd3)
        root.addWidget(self.messageLabel)
        root.addLayout(button_layout)
        root.addStretch(1)

        self.btnOK.clicked.connect(self.button_enter_verify)
        self.btnCancel.clicked.connect(self.button_register_verify)
        self.nameEd3.returnPressed.connect(self.button_enter_verify)

    def _user_file(self, username):
        return USER_DIR / f"{username}.txt"

    def _validate_username(self, username):
        return bool(username) and "/" not in username and "\\" not in username and username not in {".", ".."}

    def button_register_verify(self):
        USER_DIR.mkdir(exist_ok=True)
        username = self.nameEd1.text().strip()
        password = self.nameEd3.text()

        if not self._validate_username(username) or not password:
            self.messageLabel.setText("请输入有效账号和密码")
            return

        self._user_file(username).write_text(password, encoding="utf-8")
        self.messageLabel.setText("注册成功")

    def button_enter_verify(self):
        USER_DIR.mkdir(exist_ok=True)
        username = self.nameEd1.text().strip()
        password = self.nameEd3.text()

        if not self._validate_username(username) or not password:
            self.messageLabel.setText("请输入账号和密码")
            return

        user_file = self._user_file(username)
        if not user_file.exists():
            self.messageLabel.setText("账号不存在")
            return

        stored_password = user_file.read_text(encoding="utf-8").rstrip("\n")
        if stored_password == password:
            global administrator
            administrator = 1 if username.startswith("GM") else 0
            self.accept()
            return

        self.messageLabel.setText("密码错误")


if __name__ == "__main__":
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    window_application = QtWidgets.QApplication(sys.argv)
    window_application.setStyle("Fusion")

    login_ui = LoginDialog()
    if login_ui.exec_() == QtWidgets.QDialog.Accepted:
        MainWindow = QtWidgets.QMainWindow()
        ui = Ui_MainWindow()
        ui.setupUi(MainWindow)
        MainWindow.show()
        sys.exit(window_application.exec_())
