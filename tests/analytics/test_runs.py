from reports import report

from review_app.analytics import aliases, limits, runs


def test_label_from_the_name_after_skill_validation():
    f = runs.label_from_filename
    assert f("Trigger_case_Bermet_v2_skill_validation-Qwen-omp.md") == "Qwen-omp"
    assert f("Trigger_case_Bermet_v2_skill_validation-0.10.0-DS-OMP.md") == "0.10.0-DS-OMP"
    assert f("Case_skill_validation.md") == "Case_skill_validation"  # nothing after the marker: the whole name
    assert f("Trigger_case_Bermet_v2_5860_r91_f4c8.md") == "Trigger_case_Bermet_v2_5860_r91_f4c8"
    assert f("no_extension") == "no_extension"


def test_build_runs_reads_files_and_labels_them():
    res = runs.build_runs(
        [
            ("A_skill_validation-Qwen.md", report().encode()),
            ("B_skill_validation-DS.md", report(run_id="r2", skill="0.10.0").encode()),
        ]
    )
    assert [r.label for r in res.runs] == ["Qwen", "DS"]
    assert [r.report.skill_version for r in res.runs] == ["0.9.0", "0.10.0"]
    assert res.issues == []


def test_same_run_id_twice_is_kept_once_and_reported():
    res = runs.build_runs([("a.md", report().encode()), ("b.md", report().encode())])
    assert [r.filename for r in res.runs] == ["a.md"]
    assert any("b.md" in i and "same Run ID" in i for i in res.issues)


def test_equal_labels_are_numbered():
    res = runs.build_runs(
        [("x_skill_validation-Q.md", report().encode()), ("y_skill_validation-Q.md", report(run_id="r2").encode())]
    )
    assert [r.label for r in res.runs] == ["Q", "Q (2)"]


def test_a_bad_file_is_reported_and_the_rest_loads():
    res = runs.build_runs(
        [("notes.md", b"# Something else\n"), ("bin.md", b"\xff\xfe\x00"), ("ok.md", report().encode())]
    )
    assert [r.filename for r in res.runs] == ["ok.md"]
    assert any("notes.md" in i for i in res.issues) and any("bin.md" in i for i in res.issues)


def test_limits(monkeypatch):
    monkeypatch.setattr(limits, "MAX_FILE_BYTES", 50)
    res = runs.build_runs([("big.md", report().encode())])
    assert res.runs == [] and any("big.md" in i and "too large" in i for i in res.issues)
    monkeypatch.setattr(limits, "MAX_FILE_BYTES", 10**6)
    monkeypatch.setattr(limits, "MAX_FILES", 1)
    res = runs.build_runs([("a.md", report().encode()), ("b.md", report(run_id="r2").encode())])
    assert len(res.runs) == 1 and any("at most 1" in i for i in res.issues)


def test_issues_of_the_parser_carry_the_file_name():
    res = runs.build_runs([("a.md", report(outcomes=(9, 1, 1, 1, 0)).encode())])
    assert len(res.runs) == 1 and any(i.startswith("a.md:") for i in res.issues)


def test_workbook_key_is_the_tail_of_the_run_id():
    res = runs.build_runs(
        [("a.md", report(run_id="2026-11-23T08-42-14Z__Trigger_case_Bermet_v2_5860__58602e").encode())]
    )
    assert res.runs[0].workbook_key == "58602e"
    assert runs.workbook_key("no-separator") == "no-separator"


def test_skill_version_sorts_as_numbers():
    assert sorted(["0.10.0", "0.9.3", "0.7.0"], key=runs.version_key) == ["0.7.0", "0.9.3", "0.10.0"]
    assert runs.version_key("weird") < runs.version_key("0.1.0")


def test_aliases_map_old_rule_ids_to_current_ones():
    assert aliases.current("QLT-CMP-03", True) == "WRK-PRC-02"
    assert aliases.current("WRK-EVD-04", True) == "WRK-PRC-02"
    assert aliases.current("WRK-XRF-06", True) == "WRK-XRF-02"
    assert aliases.current("QLT-CMP-03", False) == "QLT-CMP-03"
    assert aliases.current("WRK-TRL-01", True) == "WRK-TRL-01"
