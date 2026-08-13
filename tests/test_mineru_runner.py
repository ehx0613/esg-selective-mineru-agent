import fitz

from esg_selective_mineru.mineru_runner import _create_page_subset_pdf, _page_batches, _split_mineru_command


def test_create_page_subset_pdf_keeps_only_selected_pages(tmp_path):
    source_path = tmp_path / "source.pdf"
    doc = fitz.open()
    try:
        for page_number in range(1, 6):
            page = doc.new_page()
            page.insert_text((72, 72), f"page {page_number}")
        doc.save(source_path)
    finally:
        doc.close()

    subset_path = _create_page_subset_pdf(source_path, [2, 4], tmp_path)

    subset = fitz.open(subset_path)
    try:
        assert len(subset) == 2
        assert "page 2" in subset[0].get_text()
        assert "page 4" in subset[1].get_text()
    finally:
        subset.close()


def test_create_page_subset_pdf_uses_ascii_safe_filename(tmp_path):
    source_path = tmp_path / "新华医疗2025年度ESG报告.pdf"
    doc = fitz.open()
    try:
        page = doc.new_page()
        page.insert_text((72, 72), "page 1")
        doc.save(source_path)
    finally:
        doc.close()

    subset_path = _create_page_subset_pdf(source_path, [1], tmp_path)

    assert subset_path.name.startswith("mineru_pages_")
    subset_path.name.encode("ascii")


def test_page_batches_keeps_selected_pages_in_small_groups():
    pages = [2, 9, 12, 16, 17, 19, 25, 27, 29, 33, 34, 35]

    assert _page_batches(pages, batch_size=4) == [
        [2, 9, 12, 16],
        [17, 19, 25, 27],
        [29, 33, 34, 35],
    ]
    assert _page_batches(pages) == [[page] for page in pages]


def test_split_mineru_command_removes_path_quotes():
    command = (
        r'C:\Users\18130\.conda\envs\mineru\Scripts\mineru.exe '
        r'-p "C:\Users\18130\PycharmProjects\爬虫\esg-selective-mineru-agent\output\job\mineru_pages.pdf" '
        r'-o "C:\Users\18130\PycharmProjects\爬虫\esg-selective-mineru-agent\output\job\mineru_cache" '
        r'--backend pipeline --method auto --lang ch'
    )

    parts = _split_mineru_command(command)

    assert parts[2].endswith(r"PycharmProjects\爬虫\esg-selective-mineru-agent\output\job\mineru_pages.pdf")
    assert parts[2][0] != '"'
    assert parts[4].endswith(r"PycharmProjects\爬虫\esg-selective-mineru-agent\output\job\mineru_cache")
    assert parts[4][0] != '"'
    assert parts[0] == r"C:\Users\18130\.conda\envs\mineru\Scripts\mineru.exe"
    assert r"C:\Users" in parts[2]
