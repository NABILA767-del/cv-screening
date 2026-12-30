from cvscreen.anonymize import anonymize
from cvscreen.normalize import normalize_skill, skill_matches


def test_normalize_synonyms_and_case():
    assert normalize_skill("MS Excel") == "excel"
    assert normalize_skill("  SQL Server ") == "sql"
    assert normalize_skill("A/P") == "accounts payable"
    assert normalize_skill("Reconciliations") == "reconciliation"


def test_skill_matches_whole_word_only():
    assert skill_matches("sql", "sql reporting")
    assert skill_matches("excel", "Microsoft Excel")
    assert not skill_matches("java", "javascript")
    assert not skill_matches("c", "c++")


def test_anonymize_removes_identity_but_keeps_dates():
    text = ("Name: Jean Dupont. jean@mail.com, 555-123-4567. Age: 34. 12 Baker Street. "
            "Born on 12/05/1990. Worked 2010 - 2014 with SQL.")
    out = anonymize(text)
    for leaked in ("Jean", "jean@mail.com", "555-123-4567", "34", "Baker", "1990"):
        assert leaked not in out
    assert "2010 - 2014" in out and "SQL" in out
