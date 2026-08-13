from esg_selective_mineru.extractor import _align_result_to_target_year
from esg_selective_mineru.quality import validate_and_score_result


FIELD = {
    "field_key": "employee_training_hours",
    "name_cn": "员工培训小时",
    "indicator_type": "quantitative",
    "aliases": ["培训总时长", "年度培训总时长"],
}


def _result(value: str = "36500"):
    return {
        "field_key": "employee_training_hours",
        "matched": True,
        "value": value,
        "unit": "小时",
        "year": "2022",
        "evidence": "年度培训总时长\n小时\n35,000\n36,500\n38,700",
        "source_chunk_id": "c1",
        "reason": "",
    }


def test_align_result_to_target_year_from_horizontal_table():
    contexts = {
        "employee_training_hours": [
            {
                "chunk_id": "c1",
                "text": "指标 单位 2020 2021 2022\n年度培训总时长 小时 35,000 36,500 38,700",
            }
        ]
    }

    aligned = _align_result_to_target_year(_result(), FIELD, contexts, "2022")

    assert aligned["value"] == "38700"
    assert aligned["year"] == "2022"
    assert "2022" in aligned["evidence"]
    assert "year_aligned_from_table" in aligned["reason"]


def test_align_result_to_target_year_from_wrapped_table_header():
    contexts = {
        "employee_training_hours": [
            {
                "chunk_id": "c1",
                "text": "2020 年\n2021 年\n2022 年\n年度培训总时长\n小时\n35,000\n36,500\n38,700",
            }
        ]
    }

    aligned = _align_result_to_target_year(_result(), FIELD, contexts, "2022")

    assert aligned["value"] == "38700"
    assert aligned["year"] == "2022"
    assert "2022" in aligned["evidence"]
    assert "year_aligned_from_table" in aligned["reason"]


def test_align_result_corrects_non_monotonic_pdf_year_order():
    contexts = {
        "employee_training_hours": [
            {
                "chunk_id": "c1",
                "text": "指标名称\n单位\n2021 年\n2022 年\n2020 年\n年度培训总时长\n小时\n35,000\n36,500\n38,700",
            }
        ]
    }

    aligned = _align_result_to_target_year(_result(), FIELD, contexts, "2022")

    assert aligned["value"] == "38700"
    assert aligned["year"] == "2022"
    assert "2021" in aligned["evidence"]
    assert "2022" in aligned["evidence"]
    assert "year_aligned_from_table" in aligned["reason"]


def test_align_result_ignores_numbers_before_current_field_and_dedupes_years():
    contexts = {
        "employee_training_hours": [
            {
                "chunk_id": "c1",
                "text": (
                    "2020 2020 2021 2021 2022 2022 "
                    "兼职员工人数 人 0 0 0 "
                    "年度培训总时长 小时 35,000 36,500 38,700 "
                    "中国大陆员工人数 人 7,981 8,049 8,276"
                ),
            }
        ]
    }

    aligned = _align_result_to_target_year(_result(), FIELD, contexts, "2022")

    assert aligned["value"] == "38700"
    assert aligned["year"] == "2022"
    assert "year_aligned_from_table" in aligned["reason"]


def test_align_result_uses_field_alias_not_wrong_evidence_line():
    field = {
        "field_key": "work_injury_incidents",
        "name_cn": "工伤事故",
        "indicator_type": "quantitative",
        "aliases": ["工伤", "工伤事故数", "因工受伤", "总工伤人数"],
    }
    row = {
        "field_key": "work_injury_incidents",
        "matched": True,
        "value": "10317",
        "unit": "人",
        "year": "2023",
        "evidence": "参与安全教育培训人次 人次 9,862 9,325 10,317",
        "source_chunk_id": "c1",
        "reason": "",
    }
    contexts = {
        "work_injury_incidents": [
            {
                "chunk_id": "c1",
                "text": (
                    "议题 指标 单位 2021年 2022年 2023年\n"
                    "员工培训 参与安全教育培训人次 人次 9,862 9,325 10,317\n"
                    "职业健康与安全生产 总工伤人数 人 9 5 8\n"
                ),
            }
        ]
    }

    aligned = _align_result_to_target_year(row, field, contexts, "2023")

    assert aligned["value"] == "8"
    assert "总工伤人数" in aligned["evidence"]


def test_align_result_prefers_total_water_usage_field_line():
    field = {
        "field_key": "water_consumption_total",
        "name_cn": "用水量",
        "indicator_type": "quantitative",
        "aliases": ["总用水量", "用水总量", "取水量", "耗水量", "新鲜水用量"],
    }
    row = {
        "field_key": "water_consumption_total",
        "matched": True,
        "value": "1139032",
        "unit": "吨",
        "year": "2023",
        "evidence": "地表水取水量 吨 1,269,306 1,126,641 1,139,032",
        "source_chunk_id": "c1",
        "reason": "",
    }
    contexts = {
        "water_consumption_total": [
            {
                "chunk_id": "c1",
                "text": (
                    "2021 2022 2023\n"
                    "地表水取水量 吨 1,269,306 1,126,641 1,139,032\n"
                    "地下水取水量 吨 561,742 583,273 576,879\n"
                    "总用水量 吨 73,546,206 70,439,637 69,113,761\n"
                ),
            }
        ]
    }

    aligned = _align_result_to_target_year(row, field, contexts, "2023")

    assert aligned["value"] == "69113761"
    assert "总用水量" in aligned["evidence"]


def test_align_result_prefers_total_water_when_header_is_several_lines_above():
    field = {
        "field_key": "water_consumption_total",
        "name_cn": "总用水量",
        "indicator_type": "quantitative",
        "unit_examples": ["吨", "立方米"],
        "aliases": ["总用水量", "用水总量", "取水量", "耗水量", "新鲜水用量"],
        "forbidden_any": ["地表水", "地下水", "市政购水"],
    }
    row = {
        "field_key": "water_consumption_total",
        "matched": True,
        "value": "1139032",
        "unit": "吨",
        "year": "2023",
        "evidence": "地表水取水量 吨 1,269,306 1,126,641 1,139,032",
        "source_chunk_id": "c1",
        "reason": "",
    }
    contexts = {
        "water_consumption_total": [
            {
                "chunk_id": "c1",
                "text": (
                    "指标 单位 2021 2022 2023\n"
                    "水资源管理 其中：市政购水量 吨 340,852 344,786 425,614\n"
                    "地表水取水量 吨 1,269,306 1,126,641 1,139,032\n"
                    "地下水取水量 吨 561,742 583,273 576,879\n"
                    "总用水量 吨 73,546,206 70,439,637 69,113761\n"
                ),
            }
        ]
    }

    aligned = _align_result_to_target_year(row, field, contexts, "2023")

    assert aligned["value"] == "69113761"
    assert "总用水量" in aligned["evidence"]
    assert "地表水取水量" not in aligned["evidence"]


def test_quantitative_result_rejects_ambiguous_evidence_without_target_year():
    row = {
        "field_key": "employee_training_hours",
        "name_cn": "员工培训小时",
        "category": "S",
        "indicator_type": "quantitative",
        "matched": True,
        "value": "36500",
        "unit": "小时",
        "year": "2022",
        "evidence": "年度培训总时长 小时 35,000 36,500 38,700",
        "source_page": 34,
        "confidence": 0.95,
    }

    checked = validate_and_score_result(row, target_year="2022", field=FIELD)

    assert "target_year_not_in_evidence" in checked["quality_warnings"]
    assert "ambiguous_multi_number_evidence_without_target_year" in checked["quality_warnings"]
    assert "weak_evidence" in checked["quality_warnings"]
    assert "rejected_unreliable_quantitative_evidence" in checked["quality_warnings"]
    assert checked["matched"] is False
    assert checked["confidence"] == 0.35


def test_align_result_can_rescue_unmatched_quantitative_table_row():
    field = {
        "field_key": "water_consumption_total",
        "name_cn": "总用水量",
        "indicator_type": "quantitative",
        "unit_examples": ["吨", "立方米"],
        "aliases": ["总用水量", "用水总量", "新鲜水取水总量", "取水总量"],
    }
    row = {
        "field_key": "water_consumption_total",
        "matched": False,
        "value": "",
        "unit": "",
        "year": "",
        "evidence": "",
        "source_chunk_id": "c1",
        "reason": "LLM did not see a complete number.",
    }
    contexts = {
        "water_consumption_total": [
            {
                "chunk_id": "c1",
                "text": (
                    "议题 指标 单位 2021年 2022年 2023年\n"
                    "水资源管理 总用水量 吨 73,546,206 70,439,637 69,113,761\n"
                    "循环用水量 吨 71,374,306 68,384,937 66,972,236\n"
                ),
            }
        ]
    }

    aligned = _align_result_to_target_year(row, field, contexts, "2023")

    assert aligned["matched"] is True
    assert aligned["value"] == "69113761"
    assert aligned["unit"] == "吨"
    assert "deterministic_year_table_match" in aligned["reason"]


def test_quantitative_single_value_evidence_gets_calibrated_confidence():
    field = {
        "field_key": "employee_total",
        "name_cn": "员工总数",
        "indicator_type": "quantitative",
        "aliases": ["员工总人数", "员工人数", "雇员总数", "在职员工"],
    }
    row = {
        "field_key": "employee_total",
        "name_cn": "员工总数",
        "category": "S",
        "indicator_type": "quantitative",
        "matched": True,
        "value": "8401",
        "unit": "人",
        "year": "2023",
        "evidence": "员工总人数：8,401 人",
        "source_page": "",
        "confidence": 0.35,
    }

    checked = validate_and_score_result(row, target_year="2023", field=field)

    assert checked["matched"] is True
    assert checked["confidence"] == 0.8
    assert "target_year_not_in_evidence" not in checked["quality_warnings"]
    assert "field_term_not_in_evidence" not in checked["quality_warnings"]


def test_quantitative_table_reason_can_confirm_target_year_column():
    field = {
        "field_key": "employee_total",
        "name_cn": "员工总数",
        "indicator_type": "quantitative",
        "aliases": ["员工总人数", "员工人数", "雇员总数", "在职员工"],
    }
    row = {
        "field_key": "employee_total",
        "name_cn": "员工总数",
        "category": "S",
        "indicator_type": "quantitative",
        "matched": True,
        "value": "8581",
        "unit": "人",
        "year": "2024",
        "evidence": "员工总人数 人 8,276 8,401 8,581",
        "source_page": "56",
        "confidence": 0.35,
        "reason": "证据为明确的横向表格，表头包含2022、2023、2024年，员工总人数行在2024年列对应值为8,581人。",
    }

    checked = validate_and_score_result(row, target_year="2024", field=field)

    assert checked["matched"] is True
    assert "target_year_not_in_evidence" not in checked["quality_warnings"]
    assert "ambiguous_multi_number_evidence_without_target_year" not in checked["quality_warnings"]
    assert "rejected_unreliable_quantitative_evidence" not in checked["quality_warnings"]


def test_quantitative_table_reason_can_confirm_related_field_label():
    field = {
        "field_key": "work_injury_incidents",
        "name_cn": "工伤事故/工伤人数",
        "indicator_type": "quantitative",
        "aliases": ["工伤事故", "工伤", "工伤事故数", "受工伤人数", "职业伤害"],
    }
    row = {
        "field_key": "work_injury_incidents",
        "name_cn": "工伤事故/工伤人数",
        "category": "S",
        "indicator_type": "quantitative",
        "matched": True,
        "value": "11",
        "unit": "起",
        "year": "2024",
        "evidence": "安全生产事故数 起 3 3 11",
        "source_page": "57",
        "confidence": 0.35,
        "reason": "证据中明确列出2024年安全生产事故数为11起，单位为起，符合目标年份和指标定义。",
    }

    checked = validate_and_score_result(row, target_year="2024", field=field)

    assert checked["matched"] is True
    assert "field_term_not_in_evidence" not in checked["quality_warnings"]
    assert "rejected_unreliable_quantitative_evidence" not in checked["quality_warnings"]


def test_count_field_rejects_coverage_ratio_evidence():
    field = {
        "field_key": "work_injury_incidents",
        "name_cn": "工伤事故/工伤人数",
        "indicator_type": "quantitative",
        "unit_type": "count",
        "unit_examples": ["起", "人"],
        "expected_units": ["起", "人"],
        "aliases": ["工伤事故", "总工伤人数"],
        "forbidden_any": ["保险", "覆盖率", "%"],
    }
    row = {
        "field_key": "work_injury_incidents",
        "name_cn": "工伤事故/工伤人数",
        "indicator_type": "quantitative",
        "matched": True,
        "value": "100",
        "unit": "人",
        "year": "2023",
        "evidence": "从业人员职业伤害保险覆盖率 % 100 100 100",
        "source_page": "56",
        "confidence": 1.0,
        "reason": "2023年总工伤人数为100人。",
    }

    checked = validate_and_score_result(row, target_year="2023", field=field)

    assert checked["matched"] is False
    assert "ratio_evidence_for_absolute_field" in checked["quality_warnings"]
    assert "forbidden_term_in_evidence" in checked["quality_warnings"]
    assert "rejected_unreliable_quantitative_evidence" in checked["quality_warnings"]


def test_people_hours_field_rejects_money_training_input():
    field = {
        "field_key": "safety_training",
        "name_cn": "安全生产培训情况",
        "indicator_type": "hybrid",
        "unit_type": "people_hours",
        "unit_examples": ["人次", "小时"],
        "expected_units": ["人次", "小时"],
        "aliases": ["安全教育培训人次", "安全教育培训总时长"],
        "forbidden_any": ["总投入", "万元"],
    }
    row = {
        "field_key": "safety_training",
        "name_cn": "安全生产培训情况",
        "indicator_type": "quantitative",
        "matched": True,
        "value": "137.36",
        "unit": "万元",
        "year": "2023",
        "evidence": "安全教育培训总投入 万元 72.7 83.6 137.36",
        "source_page": "56",
        "confidence": 1.0,
        "reason": "",
    }

    checked = validate_and_score_result(row, target_year="2023", field=field)

    assert checked["matched"] is False
    assert "unit_not_expected_for_field" in checked["quality_warnings"]
    assert "money_evidence_for_non_money_field" in checked["quality_warnings"]
