"""Headless smoke tests (demo mode, no API key). Run: python test_app.py"""
from streamlit.testing.v1 import AppTest


def ask(question):
    at = AppTest.from_file("app.py", default_timeout=30).run()
    assert not at.exception, at.exception
    at.text_area[0].set_value(question)
    next(b for b in at.button if "Solve" in b.label).click()
    at.run()
    assert not at.exception, at.exception
    text = " ".join(m.value for m in at.markdown)
    errors = " ".join(e.value for e in at.error)
    return text, errors


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    return cond


results = []
t, _ = ask("explain binary search")
results.append(check("binary search routes correctly", "binary_search" in t.lower() or "mid" in t.lower()))
t, _ = ask("implement quicksort")
results.append(check("quicksort no longer returns merge sort", "quick_sort" in t and "merge" not in t.lower().split("quick_sort")[0][-50:]))
t, e = ask("what is a decorator in python")
results.append(check("unknown topic gives clear message, not binary search", "demo mode only covers" in e.lower() and "binary_search" not in t.lower()))
t, e = ask("write a REST API in Flask")
results.append(check("second unknown topic handled", "demo mode only covers" in e.lower()))
t, _ = ask("reverse a linked list")
results.append(check("linked list routes correctly", "linked" in t.lower()))
raise SystemExit(0 if all(results) else 1)
