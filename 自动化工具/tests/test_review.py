import pytest
import warnings
from tax_core.review import review_required, mark_reviewed, get_review_status, _resolve_target


class TestReviewRequired:
    def test_unreviewed_function_warns(self):
        @review_required("测试描述")
        def sample_func():
            return 42

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = sample_func()
            assert result == 42
            assert len(w) == 1
            assert "尚未通过人工复核" in str(w[0].message)
            assert "测试描述" in str(w[0].message)

    def test_reviewed_function_no_warn(self):
        @review_required("测试描述2")
        def sample_func2():
            return 99

        target = _resolve_target(sample_func2)
        target._review_passed = True
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = sample_func2()
            assert result == 99
            assert len(w) == 0

    def test_mark_reviewed_via_original_func(self):
        @review_required("标记测试")
        def func_to_review():
            return "ok"

        target = _resolve_target(func_to_review)
        assert target._review_passed is False

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            func_to_review()
            assert len(w) == 1

        target._review_passed = True
        target._reviewer = "手动标记"
        assert target._review_passed is True

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = func_to_review()
            assert result == "ok"
            assert len(w) == 0

    def test_mark_reviewed_not_found(self):
        result = mark_reviewed("nonexistent_func_xyz")
        assert result is False

    def test_decorator_preserves_function_name(self):
        @review_required("名称保留测试")
        def my_special_func():
            return True

        assert my_special_func.__name__ == "my_special_func"

    def test_decorator_preserves_return_value(self):
        @review_required("返回值测试")
        def add_func(a, b):
            return a + b

        target = _resolve_target(add_func)
        target._review_passed = True
        assert add_func(3, 7) == 10

    def test_get_review_status(self):
        from tax_core.review import _REVIEWED_FUNCTIONS
        mark_reviewed("calculate_vat", reviewer="pytest_status_test")
        assert any("calculate_vat" in key for key in _REVIEWED_FUNCTIONS)

    def test_resolve_target(self):
        @review_required("resolve测试")
        def inner():
            pass

        assert _resolve_target(inner) is inner._original_func
        assert _resolve_target(inner)._review_required is True
        plain = lambda: None
        assert _resolve_target(plain) is plain
