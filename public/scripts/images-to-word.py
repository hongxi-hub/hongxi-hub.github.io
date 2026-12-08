
"""
批量图片转 Word 工具

功能：
1. 遍历指定主文件夹下的所有子文件夹。
2. 收集子文件夹中的常见图片格式。
3. 按文件名自然排序。
4. 修正手机照片的 EXIF 方向。
5. 将透明背景转换为白色。
6. 根据图片比例自动调整 Word 中的显示尺寸。
7. 每张图片单独占据一页。
8. 每个子文件夹分别生成一个 Word 文档。

依赖：
    pip install Pillow python-docx

目录结构示例：
    脚本目录/
    ├── images-to-word.py
    └── input_images/
        ├── 文件夹1/
        │   ├── 1.jpg
        │   └── 2.jpg
        ├── 文件夹2/
        │   ├── 1.png
        │   └── 2.png
        └── Word输出/

运行：
    python images-to-word.py
"""

from pathlib import Path
import re
import tempfile

from PIL import Image, ImageOps
from docx import Document
from docx.shared import Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH


# ============================================================
# 一、参数设置
# ============================================================

# 获取脚本所在目录
BASE_DIR = Path(__file__).resolve().parent

# 输入主文件夹
# 其中每个子文件夹将分别生成一个 Word 文档
INPUT_ROOT = BASE_DIR / "input_images"

# Word 文档输出文件夹
OUTPUT_ROOT = INPUT_ROOT / "Word输出"

# 支持的图片格式
IMAGE_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".tif",
    ".tiff",
    ".webp"
)

# Word 页面设置
PAGE_MARGIN_CM = 1.5

# 图片在 Word 中的最大显示尺寸
MAX_WIDTH_CM = 16.0
MAX_HEIGHT_CM = 23.0

# JPEG 临时图片保存质量
JPEG_QUALITY = 95


# ============================================================
# 二、文件排序与收集
# ============================================================

def natural_sort_key(filename):
    """
    自然排序辅助函数。

    例如：
        1.jpg
        2.jpg
        10.jpg
    """
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r"(\d+)", str(filename))
    ]


def collect_image_files(folder_path):
    """
    获取指定文件夹中的图片文件。

    只读取当前文件夹，不递归读取子文件夹。
    """
    folder_path = Path(folder_path)

    image_files = [
        path
        for path in folder_path.iterdir()
        if path.is_file()
        and path.suffix.lower() in IMAGE_EXTENSIONS
    ]

    image_files.sort(
        key=lambda path: natural_sort_key(path.name)
    )

    return image_files


# ============================================================
# 三、图片预处理
# ============================================================

def prepare_image(image_path, output_path):
    """
    预处理图片并保存为临时 JPEG。

    处理内容：
    1. 修正 EXIF 方向信息。
    2. 将透明背景转换为白色。
    3. 转换为 RGB 模式。
    4. 保存为 JPEG。

    返回：
        图片宽度、图片高度。
    """
    with Image.open(image_path) as img:

        # 修正手机照片方向
        img = ImageOps.exif_transpose(img)

        # 处理透明背景
        has_transparency = (
            "A" in img.getbands()
            or (
                img.mode == "P"
                and "transparency" in img.info
            )
        )

        if has_transparency:

            img = img.convert("RGBA")

            # 创建白色背景
            background = Image.new(
                "RGB",
                img.size,
                (255, 255, 255)
            )

            # 将原图透明区域合成到白色背景
            background.paste(
                img,
                mask=img.getchannel("A")
            )

            img = background

        else:
            img = img.convert("RGB")

        # 获取处理后的图片尺寸
        width, height = img.size

        # 保存为 JPEG
        img.save(
            output_path,
            format="JPEG",
            quality=JPEG_QUALITY
        )

    return width, height


# ============================================================
# 四、图片尺寸计算
# ============================================================

def calculate_image_size(
    original_width,
    original_height,
    max_width_cm=MAX_WIDTH_CM,
    max_height_cm=MAX_HEIGHT_CM
):
    """
    根据原始图片宽高比，计算 Word 中的显示尺寸。

    在不改变图片宽高比的前提下，
    使图片宽度和高度均不超过设定值。

    返回：
        图片显示宽度、图片显示高度，单位为厘米。
    """
    if original_width <= 0 or original_height <= 0:
        raise ValueError("图片宽度和高度必须大于 0。")

    aspect_ratio = original_height / original_width

    # 首先以最大宽度为基准
    width_cm = max_width_cm
    height_cm = width_cm * aspect_ratio

    # 如果高度超过限制，则以最大高度重新计算
    if height_cm > max_height_cm:
        height_cm = max_height_cm
        width_cm = height_cm / aspect_ratio

    return width_cm, height_cm


# ============================================================
# 五、Word 页面设置
# ============================================================

def configure_document(doc):
    """
    设置 Word 文档的页面边距。
    """
    for section in doc.sections:
        section.top_margin = Cm(PAGE_MARGIN_CM)
        section.bottom_margin = Cm(PAGE_MARGIN_CM)
        section.left_margin = Cm(PAGE_MARGIN_CM)
        section.right_margin = Cm(PAGE_MARGIN_CM)


# ============================================================
# 六、单个文件夹转换为 Word
# ============================================================

def convert_folder_to_docx(folder_path, output_path):
    """
    将一个文件夹中的图片转换为 Word 文档。

    每张图片单独占据一页。
    """
    folder_path = Path(folder_path)
    output_path = Path(output_path)

    # 获取图片文件
    image_files = collect_image_files(folder_path)

    if not image_files:
        print(f"跳过：{folder_path.name}（没有找到图片）")
        return False

    print(
        f"\n正在处理：{folder_path.name}"
        f"（共 {len(image_files)} 张图片）"
    )

    try:
        # 创建 Word 文档
        doc = Document()

        # 设置页面
        configure_document(doc)

        # 创建临时目录，统一保存预处理后的图片
        with tempfile.TemporaryDirectory() as temp_dir:

            temp_dir = Path(temp_dir)

            for i, image_path in enumerate(image_files):

                # 生成临时 JPEG 文件路径
                temp_path = temp_dir / f"{i:06d}.jpg"

                # 图片预处理
                width, height = prepare_image(
                    image_path,
                    temp_path
                )

                # 计算 Word 中的图片尺寸
                width_cm, height_cm = calculate_image_size(
                    width,
                    height
                )

                # 从第二张图片开始分页
                if i > 0:
                    doc.add_page_break()

                # 添加图片段落
                paragraph = doc.add_paragraph()
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

                # 插入图片
                run = paragraph.add_run()
                run.add_picture(
                    str(temp_path),
                    width=Cm(width_cm),
                    height=Cm(height_cm)
                )

                print(f"  已处理：{image_path.name}")

        # 创建输出目录
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # 保存 Word 文件
        doc.save(output_path)

        print(f"完成：{output_path}")
        return True

    except Exception as error:
        print(f"处理失败：{folder_path.name}")
        print(f"错误信息：{error}")
        return False


# ============================================================
# 七、主程序
# ============================================================

def main():

    print("=" * 50)
    print("批量图片转 Word 工具")
    print("=" * 50)

    # 检查输入主文件夹
    if not INPUT_ROOT.is_dir():
        print(f"错误：输入文件夹不存在：{INPUT_ROOT}")
        return

    # 创建输出文件夹
    OUTPUT_ROOT.mkdir(
        parents=True,
        exist_ok=True
    )

    # 获取主目录下的所有子文件夹
    subfolders = [
        path
        for path in INPUT_ROOT.iterdir()
        if path.is_dir()
        and path.resolve() != OUTPUT_ROOT.resolve()
    ]

    # 按文件夹名称自然排序
    subfolders.sort(
        key=lambda path: natural_sort_key(path.name)
    )

    if not subfolders:
        print("没有找到需要处理的子文件夹。")
        return

    print(f"\n找到 {len(subfolders)} 个子文件夹。")

    success_count = 0
    skipped_or_failed_count = 0

    # 逐个处理子文件夹
    for folder_path in subfolders:

        output_path = OUTPUT_ROOT / f"{folder_path.name}.docx"

        success = convert_folder_to_docx(
            folder_path,
            output_path
        )

        if success:
            success_count += 1
        else:
            skipped_or_failed_count += 1

    # 输出处理统计
    print("\n" + "=" * 50)
    print("全部处理完成！")
    print(f"成功生成：{success_count} 个 Word 文档")
    print(f"跳过或失败：{skipped_or_failed_count} 个文件夹")
    print(f"输出目录：{OUTPUT_ROOT}")
    print("=" * 50)


if __name__ == "__main__":
    main()
