
"""
Python 源代码批量汇总工具

功能：
1. 批量读取指定文件夹中的 Python 文件。
2. 按文件名自然排序。
3. 将所有 Python 源代码汇总到一个 TXT 文件。
4. 为每个文件添加编号、文件名及分隔标记。
5. 支持选择是否递归读取子文件夹。

依赖：
    无第三方依赖，使用 Python 标准库。

目录结构示例：
    脚本目录/
    ├── collect-python-scripts.py
    └── python_files/
        ├── script1.py
        ├── script2.py
        └── script10.py

运行：
    python collect-python-scripts.py
"""

from pathlib import Path
import re


# ============================================================
# 一、参数设置
# ============================================================

# 获取脚本所在目录
BASE_DIR = Path(__file__).resolve().parent

# 待读取的 Python 文件夹
INPUT_FOLDER = BASE_DIR / "python_files"

# 汇总结果输出路径
OUTPUT_FILE = BASE_DIR / "Python代码汇总.txt"

# 是否递归读取子文件夹
RECURSIVE = False

# 是否使用自然排序
NATURAL_SORT = True

# 汇总文件编码
OUTPUT_ENCODING = "utf-8"


# ============================================================
# 二、文件排序
# ============================================================

def natural_sort_key(filename):
    """
    自然排序辅助函数。

    例如：
        script1.py
        script2.py
        script10.py
    """
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r"(\d+)", str(filename))
    ]


# ============================================================
# 三、获取 Python 文件
# ============================================================

def collect_python_files(folder_path, recursive=False):
    """
    获取指定文件夹中的 Python 文件。

    参数：
        folder_path:
            输入文件夹路径。

        recursive:
            False：只读取当前文件夹。
            True：递归读取所有子文件夹。

    返回：
        按文件名排序的 Python 文件列表。
    """
    folder_path = Path(folder_path)

    if not folder_path.is_dir():
        raise NotADirectoryError(
            f"文件夹不存在：{folder_path}"
        )

    if recursive:
        py_files = folder_path.rglob("*.py")
    else:
        py_files = folder_path.glob("*.py")

    # 排除当前输出文件，避免重复汇总
    output_resolved = OUTPUT_FILE.resolve()

    py_files = [
        path
        for path in py_files
        if path.is_file()
        and path.resolve() != output_resolved
    ]

    # 排序
    if NATURAL_SORT:
        py_files.sort(
            key=lambda path: natural_sort_key(
                path.relative_to(folder_path).as_posix()
            )
        )
    else:
        py_files.sort(
            key=lambda path: path.name.lower()
        )

    return py_files


# ============================================================
# 四、读取 Python 源代码
# ============================================================

def read_python_file(file_path):
    """
    读取 Python 文件内容。

    优先使用 utf-8-sig 编码，
    自动处理 UTF-8 BOM。

    如果遇到编码问题，则返回错误信息。
    """
    try:
        code = Path(file_path).read_text(
            encoding="utf-8-sig"
        )

        return code, None

    except UnicodeDecodeError:
        return None, "文件不是有效的 UTF-8 编码，无法正常读取。"

    except Exception as error:
        return None, str(error)


# ============================================================
# 五、生成代码汇总文件
# ============================================================

def export_python_codes(py_files, output_file):
    """
    将 Python 文件内容汇总到 TXT 文件。

    参数：
        py_files:
            Python 文件路径列表。

        output_file:
            输出 TXT 文件路径。
    """
    output_file = Path(output_file)

    # 创建输出目录
    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    success_count = 0
    failure_count = 0

    with output_file.open(
        "w",
        encoding=OUTPUT_ENCODING
    ) as out:

        out.write("Python 源代码汇总\n")
        out.write("=" * 80 + "\n")
        out.write(f"文件总数：{len(py_files)}\n")
        out.write("=" * 80 + "\n")

        if not py_files:
            out.write("\n指定文件夹内没有找到 Python 文件。\n")

        for index, py_file in enumerate(
            py_files,
            start=1
        ):

            code, error = read_python_file(py_file)

            out.write("\n")
            out.write("=" * 80 + "\n")
            out.write(f"文件编号：{index}\n")
            out.write(f"文件名称：{py_file.name}\n")
            out.write(f"文件路径：{py_file}\n")
            out.write("=" * 80 + "\n\n")

            if error:
                out.write(f"读取失败：{py_file.name}\n")
                out.write(f"错误信息：{error}\n")

                failure_count += 1
                print(f"读取失败：{py_file.name}")

            else:
                out.write(code)
                out.write("\n\n")

                success_count += 1
                print(f"已读取：{py_file.name}")

    print("\n代码汇总完成！")
    print(f"找到文件：{len(py_files)} 个")
    print(f"成功读取：{success_count} 个")
    print(f"读取失败：{failure_count} 个")
    print(f"输出文件：{output_file}")


# ============================================================
# 六、主程序
# ============================================================

def main():

    print("=" * 50)
    print("Python 源代码批量汇总工具")
    print("=" * 50)

    # 获取 Python 文件
    try:
        py_files = collect_python_files(
            INPUT_FOLDER,
            recursive=RECURSIVE
        )

    except Exception as error:
        print(f"获取文件失败：{error}")
        return

    print(f"\n找到 {len(py_files)} 个 Python 文件。")

    # 输出汇总文件
    try:
        export_python_codes(
            py_files,
            OUTPUT_FILE
        )

    except Exception as error:
        print(f"生成汇总文件失败：{error}")


if __name__ == "__main__":
    main()
