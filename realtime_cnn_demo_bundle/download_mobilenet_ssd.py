from pathlib import Path
from urllib.request import urlretrieve


BASE_DIR = Path(__file__).resolve().parent

FILES = {
    "MobileNetSSD_deploy.prototxt": (
        "https://raw.githubusercontent.com/chuanqi305/MobileNet-SSD/master/"
        "deploy.prototxt"
    ),
    "MobileNetSSD_deploy.caffemodel": (
        "https://github.com/chuanqi305/MobileNet-SSD/raw/master/"
        "mobilenet_iter_73000.caffemodel"
    ),
}


def main():
    for filename, url in FILES.items():
        target = BASE_DIR / filename
        if target.exists() and target.stat().st_size > 0:
            print(f"[已存在] {target.name}")
            continue

        print(f"[下载] {target.name}")
        urlretrieve(url, target)
        print(f"[完成] {target} ({target.stat().st_size / 1024 / 1024:.2f} MB)")

    print("\nMobileNet-SSD 文件已准备好。还需要把 improved_cnn.pth 放到本目录。")


if __name__ == "__main__":
    main()
