from pathlib import Path


def test_required_test_data_files_exist() -> None:
    base_dir = Path("test_data")
    expected_files = [
        "high_match_jd.txt",
        "high_match_resume.txt",
        "mid_match_jd.txt",
        "mid_match_resume.txt",
        "low_match_jd.txt",
        "low_match_resume.txt",
    ]

    for filename in expected_files:
        assert (base_dir / filename).exists(), f"缺少测试数据文件: {filename}"


def test_test_data_files_are_not_empty() -> None:
    for file_path in Path("test_data").glob("*.txt"):
        content = file_path.read_text(encoding="utf-8").strip()
        assert content, f"测试数据文件为空: {file_path.name}"
