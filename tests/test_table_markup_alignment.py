from esg_selective_mineru.extractor import _align_result_to_target_year


def test_align_result_keeps_html_table_row_boundaries_between_adjacent_tables():
    field = {
        "field_key": "employee_total",
        "name_cn": "员工总人数",
        "indicator_type": "quantitative",
        "aliases": ["员工总人数", "员工总数"],
        "unit_examples": ["人"],
    }
    row = {
        "field_key": "employee_total",
        "matched": True,
        "value": "53",
        "unit": "人",
        "year": "2023",
        "evidence": "残疾员工人数 人 45 35 53",
        "source_chunk_id": "c1",
        "reason": "",
    }
    contexts = {
        "employee_total": [
            {
                "chunk_id": "c1",
                "text": (
                    "<table><tr><td>指标</td><td>单位</td><td>2021</td><td>2022</td><td>2023</td></tr>"
                    "<tr><td>员工总人数</td><td>人</td><td>8,049</td><td>8,276</td><td>8,401</td></tr></table>"
                    "<table><tr><td>指标</td><td>单位</td><td>2021</td><td>2022</td><td>2023</td></tr>"
                    "<tr><td>残疾员工人数</td><td>人</td><td>45</td><td>35</td><td>53</td></tr></table>"
                ),
            }
        ],
    }

    aligned = _align_result_to_target_year(row, field, contexts, "2023")

    assert aligned["value"] == "8401"
    assert "员工总人数" in aligned["evidence"]
    assert "残疾员工人数" not in aligned["evidence"]
