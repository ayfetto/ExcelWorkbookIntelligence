import re

from workbook_intelligence.reporting.worksheet_naming import WorksheetNameAllocator


def test_allocator_enforces_excel_constraints():
    allocator = WorksheetNameAllocator()
    name = allocator.next_name("  :Bad/Name*With[Invalid]?Chars  ")

    assert len(name) <= 31
    assert not re.search(r"[:\\/?*\[\]]", name)
    assert name


def test_allocator_resolves_collisions_after_truncation():
    allocator = WorksheetNameAllocator()
    name1 = "Rule_Name_For_Collision_1234567890_A"
    name2 = "Rule_Name_For_Collision_1234567890_B"

    sheet1 = allocator.next_name(name1)
    sheet2 = allocator.next_name(name2)

    assert sheet1 != sheet2
    assert len(sheet1) <= 31
    assert len(sheet2) <= 31
    assert sheet2.endswith("_2")


def test_allocator_is_deterministic_and_case_insensitive():
    allocator = WorksheetNameAllocator()

    generated = [
        allocator.next_name("Summary"),
        allocator.next_name("summary"),
        allocator.next_name("Summary"),
    ]

    assert generated == ["Summary", "summary_2", "Summary_3"]
