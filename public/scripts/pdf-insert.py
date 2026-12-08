
"""
PDF 插入合并工具

功能：
1. 读取指定的目标 PDF 文件。
2. 获取指定文件夹中的 PDF 文件。
3. 按文件名自然排序。
4. 将这些 PDF 插入目标 PDF 的指定位置。
5. 保存合并后的 PDF 文件。

依赖：
    pip install pypdf

目录结构示例：
    脚本目录/
    ├── pdf-insert.py
    ├── target.pdf
    └── source_pdfs/
        ├── 1.pdf
        ├── 2.pdf
        └── 10.pdf

运行：
    python pdf-insert.py
"""

from pathlib import Path
import re

from pypdf import PdfReader, PdfWriter


# ============================================================
# 一、参数设置
# ============================================================

# 获取脚本所在目录
BASE_DIR = Path(__file__).resolve().parent

# 目标 PDF 文件
TARGET_PDF = BASE_DIR / "target.pdf"

# 待插入 PDF 文件夹
SOURCE_FOLDER = BASE_DIR / "source_pdfs"

# 插入位置：表示插入前保留的目标 PDF 页数
# 例如：3 表示保留原文档前 3 页，再插入其他 PDF
# 设置为 0 表示插入到目标 PDF 最前面
INSERT_AFTER = 3

# 输出 PDF 文件
OUTPUT_PDF = BASE_DIR / "merged_result.pdf"


# ============================================================
# 二、文件排序与检查
# ============================================================

def natural_sort_key(filename):
    """
    自然排序辅助函数。

    例如：
        1.pdf
        2.pdf
        10.pdf

    而不是普通字符串排序得到的：
        1.pdf
        10.pdf
        2.pdf
    """
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r"(\d+)", str(filename))
    ]


def collect_source_pdfs(source_folder, target_pdf, output_pdf):
    """
    获取待插入的 PDF 文件。

    只读取指定文件夹当前层级中的 PDF 文件，
    不递归读取子文件夹。

    自动排除目标 PDF 和输出 PDF。
    """
    if not source_folder.is_dir():
        raise FileNotFoundError(
            f"待插入文件夹不存在：{source_folder}"
        )

    target_path = target_pdf.resolve()
    output_path = output_pdf.resolve()

    source_pdfs = [
        path
        for path in source_folder.iterdir()
        if path.is_file()
        and path.suffix.lower() == ".pdf"
        and path.resolve() != target_path
        and path.resolve() != output_path
    ]

    source_pdfs.sort(
        key=lambda path: natural_sort_key(path.name)
    )

    return source_pdfs


def validate_pdf_file(pdf_path):
    """
    检查 PDF 文件是否存在、是否能够正常读取。

    返回 PdfReader 对象。
    """
    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"找不到 PDF 文件：{pdf_path}"
        )

    reader = PdfReader(str(pdf_path))

    if reader.is_encrypted:
        raise ValueError(
            f"PDF 文件已加密，暂不支持直接处理：{pdf_path.name}"
        )

    return reader


# ============================================================
# 三、PDF 插入合并
# ============================================================

def insert_pdfs_to_target(
    target_pdf_path,
    source_pdf_paths,
    insert_after_page,
    output_path
):
    """
    将多个 PDF 文件插入目标 PDF 的指定位置。

    参数：
        target_pdf_path:
            目标 PDF 文件路径。

        source_pdf_paths:
            待插入 PDF 文件路径列表。

        insert_after_page:
            插入前保留的目标 PDF 页数。
            0 表示插入到最前面。

        output_path:
            输出 PDF 文件路径。
    """

    target_pdf_path = Path(target_pdf_path)
    output_path = Path(output_path)

    # 检查目标文件
    target_reader = validate_pdf_file(target_pdf_path)

    total_pages = len(target_reader.pages)

    # 防止覆盖目标文件或待插入文件
    protected_paths = {
        target_pdf_path.resolve(),
        *(Path(path).resolve() for path in source_pdf_paths)
    }

    if output_path.resolve() in protected_paths:
        raise ValueError(
            "输出文件不能与目标 PDF 或待插入 PDF 使用相同路径。"
        )

    # 调整插入位置
    if insert_after_page < 0:
        print("提示：插入位置小于 0，已调整为 0。")
        insert_after_page = 0

    elif insert_after_page > total_pages:
        print(
            f"提示：插入位置 {insert_after_page} "
            f"超过目标 PDF 总页数 {total_pages}，"
            "将调整为追加到末尾。"
        )
        insert_after_page = total_pages

    # 创建 PDF 写入对象
    writer = PdfWriter()

    # 保留所有源文件读取对象，确保处理期间文件流可用
    source_readers = []

    # 1. 添加目标 PDF 前半部分
    for i in range(insert_after_page):
        writer.add_page(target_reader.pages[i])

    # 2. 添加待插入 PDF
    for source_path in source_pdf_paths:
        source_path = Path(source_path)

        reader = validate_pdf_file(source_path)
        source_readers.append(reader)

        for page in reader.pages:
            writer.add_page(page)

        print(f"已添加：{source_path.name}")

    # 3. 添加目标 PDF 后半部分
    for i in range(insert_after_page, total_pages):
        writer.add_page(target_reader.pages[i])

    # 创建输出目录
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # 写入输出文件
    with output_path.open("wb") as file:
        writer.write(file)

    print("\nPDF 合并完成！")
    print(f"原始目标 PDF 页数：{total_pages}")
    print(f"插入 PDF 文件数量：{len(source_pdf_paths)}")
    print(f"最终 PDF 页数：{len(writer.pages)}")
    print(f"输出位置：{output_path}")


# ============================================================
# 四、主程序
# ============================================================

def main():

    print("=" * 50)
    print("PDF 插入合并工具")
    print("=" * 50)

    # 检查目标 PDF
    if not TARGET_PDF.is_file():
        print(f"错误：找不到目标 PDF：{TARGET_PDF}")
        return

    # 获取待插入 PDF
    try:
        source_pdfs = collect_source_pdfs(
            SOURCE_FOLDER,
            TARGET_PDF,
            OUTPUT_PDF
        )

    except Exception as error:
        print(f"获取待插入文件失败：{error}")
        return

    if not source_pdfs:
        print("提示：没有找到待插入的 PDF 文件。")
        return

    print(f"\n找到 {len(source_pdfs)} 个待插入 PDF：")

    for path in source_pdfs:
        print(f"  - {path.name}")

    # 执行合并
    try:
        insert_pdfs_to_target(
            target_pdf_path=TARGET_PDF,
            source_pdf_paths=source_pdfs,
            insert_after_page=INSERT_AFTER,
            output_path=OUTPUT_PDF
        )

    except Exception as error:
        print(f"\nPDF 合并失败：{error}")


if __name__ == "__main__":
    main()
