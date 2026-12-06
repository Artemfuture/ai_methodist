def test_statistics_example_without_http():
    from app.domain.statistics import ProgramUsage, calculate_overview

    result = calculate_overview(
        programs_total=3,
        programs_published=2,
        specialists_total=3,
        usage=[ProgramUsage("prg_pine_9_11", 2, 24), ProgramUsage("prg_birch", 1, 7)],
    )
    assert result == {
        "programs_total": 3,
        "programs_published": 2,
        "specialists_total": 3,
        "sessions_total": 3,
        "participants_total": 31,
        "top_programs": [{"program_id": "prg_pine_9_11", "sessions": 2, "participants": 24}],
    }


def test_top_order_is_deterministic_and_does_not_depend_on_input_order():
    from app.domain.statistics import ProgramUsage, calculate_overview

    usage = [ProgramUsage("z", 2, 10), ProgramUsage("b", 2, 20), ProgramUsage("a", 2, 20)]
    for data in [usage, list(reversed(usage))]:
        result = calculate_overview(3, 3, 0, data, top_limit=3)
        assert [x["program_id"] for x in result["top_programs"]] == ["a", "b", "z"]
        assert result["sessions_total"] == 6
        assert result["participants_total"] == 50


def test_empty_statistics():
    from app.domain.statistics import calculate_overview

    assert calculate_overview(0, 0, 0, []) == {
        "programs_total": 0,
        "programs_published": 0,
        "specialists_total": 0,
        "sessions_total": 0,
        "participants_total": 0,
        "top_programs": [],
    }
