import json

from esg_selective_mineru.chunks import build_mineru_chunks


def test_build_mineru_chunks_maps_subset_page_to_original_page(tmp_path):
    mineru_root = tmp_path / "mineru_cache"
    auto_dir = mineru_root / "subset" / "auto"
    auto_dir.mkdir(parents=True)
    (tmp_path / "mineru_jobs.json").write_text(
        json.dumps({
            "mineru_result": {
                "batch_results": [
                    {"selected_pages": [2, 9, 11]},
                ]
            }
        }),
        encoding="utf-8",
    )
    (auto_dir / "subset_content_list.json").write_text(
        json.dumps([
            {"type": "text", "text": "catalog", "page_idx": 0},
            {"type": "text", "text": "employee total 8,276 8,401 8,581", "page_idx": 1},
        ]),
        encoding="utf-8",
    )

    chunks = build_mineru_chunks(mineru_root)

    assert [chunk["page"] for chunk in chunks] == [2, 9]
    assert chunks[1]["chunk_id"].startswith("mineru_1_p9_")


def test_build_mineru_chunks_prefers_primary_content_list_over_v2(tmp_path):
    mineru_root = tmp_path / "mineru_cache"
    auto_dir = mineru_root / "subset" / "auto"
    auto_dir.mkdir(parents=True)
    (auto_dir / "subset_content_list.json").write_text(
        json.dumps([
            {"type": "text", "text": "primary text", "page_idx": 0},
        ]),
        encoding="utf-8",
    )
    (auto_dir / "subset_content_list_v2.json").write_text(
        json.dumps([
            {"type": "text", "text": "duplicate v2 text", "page_idx": 0},
        ]),
        encoding="utf-8",
    )

    chunks = build_mineru_chunks(mineru_root)

    assert len(chunks) == 1
    assert chunks[0]["text"] == "primary text"


def test_build_mineru_chunks_dedupes_identical_pages_across_cache_dirs(tmp_path):
    mineru_root = tmp_path / "mineru_cache"
    for name in ["run_a", "run_b"]:
        auto_dir = mineru_root / name / "auto"
        auto_dir.mkdir(parents=True)
        (auto_dir / f"{name}_content_list.json").write_text(
            json.dumps([
                {"type": "text", "text": "same page text", "page_idx": 0},
            ]),
            encoding="utf-8",
        )

    chunks = build_mineru_chunks(mineru_root)

    assert len(chunks) == 1
    assert chunks[0]["text"] == "same page text"
