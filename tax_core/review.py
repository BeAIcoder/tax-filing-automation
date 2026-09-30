import functools
import logging
import warnings

logger = logging.getLogger(__name__)

_REVIEWED_FUNCTIONS = set()


def review_required(description=""):
    def decorator(func):
        func._review_required = True
        func._review_description = description
        func._review_passed = False
        func._reviewer = ""

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not func._review_passed:
                msg = (
                    f"\u26a0\ufe0f \u7a0e\u52a1\u8ba1\u7b97\u51fd\u6570 '{func.__name__}' \u5c1a\u672a\u901a\u8fc7\u4eba\u5de5\u590d\u6838\u3002"
                    f"{' (' + description + ')' if description else ''}"
                    f" \u8ba1\u7b97\u7ed3\u679c\u4ec5\u4f9b\u53c2\u8003\uff0c\u4e0d\u5f97\u76f4\u63a5\u7528\u4e8e\u6b63\u5f0f\u7a0e\u52a1\u7533\u62a5\u3002"
                    f" \u4f7f\u7528 mark_reviewed('{func.__name__}') \u6807\u8bb0\u4e3a\u5df2\u590d\u6838\u3002"
                )
                logger.warning(msg)
                warnings.warn(msg, UserWarning, stacklevel=2)
            return func(*args, **kwargs)

        wrapper._original_func = func
        wrapper._review_required = True
        wrapper._review_description = description
        return wrapper

    return decorator


def _resolve_target(obj):
    return getattr(obj, "_original_func", obj)


def mark_reviewed(func_name: str, reviewer: str = ""):
    import sys
    import inspect
    frame = sys._getframe(1)
    caller_module = frame.f_globals.get("__name__", "unknown")

    candidates = list(sys.modules.values())
    for mod in candidates:
        if mod is None:
            continue
        for attr_name in dir(mod):
            try:
                obj = getattr(mod, attr_name, None)
            except Exception:
                continue
            if obj is None:
                continue
            target = _resolve_target(obj)
            if hasattr(target, "_review_passed") and hasattr(target, "__name__") and target.__name__ == func_name:
                target._review_passed = True
                target._reviewer = reviewer or caller_module
                _REVIEWED_FUNCTIONS.add(f"{attr_name}.{func_name}")
                logger.info(
                    "\u2705 \u7a0e\u52a1\u8ba1\u7b97\u51fd\u6570 '%s' \u5df2\u7531 %s \u6807\u8bb0\u4e3a\u590d\u6838\u901a\u8fc7",
                    func_name, reviewer or caller_module,
                )
                return True
            if inspect.isclass(obj):
                for method_name in dir(obj):
                    try:
                        method = getattr(obj, method_name, None)
                    except Exception:
                        continue
                    if method is None:
                        continue
                    method_target = _resolve_target(method)
                    if hasattr(method_target, "_review_passed") and method_name == func_name:
                        method_target._review_passed = True
                        method_target._reviewer = reviewer or caller_module
                        _REVIEWED_FUNCTIONS.add(f"{attr_name}.{func_name}")
                        logger.info(
                            "\u2705 \u7a0e\u52a1\u8ba1\u7b97\u51fd\u6570 '%s' \u5df2\u7531 %s \u6807\u8bb0\u4e3a\u590d\u6838\u901a\u8fc7",
                            func_name, reviewer or caller_module,
                        )
                        return True
    logger.warning("\u672a\u627e\u5230\u9700\u8981\u590d\u6838\u7684\u51fd\u6570: %s", func_name)
    return False


def get_review_status():
    import sys
    status = {}
    for mod_name, mod in list(sys.modules.items()):
        if mod is None or mod_name.startswith("_"):
            continue
        for attr_name in dir(mod):
            try:
                obj = getattr(mod, attr_name, None)
            except Exception:
                continue
            if obj is None:
                continue
            target = _resolve_target(obj)
            if hasattr(target, "_review_required"):
                status[f"{mod_name}.{attr_name}"] = {
                    "reviewed": getattr(target, "_review_passed", False),
                    "description": getattr(target, "_review_description", ""),
                    "reviewer": getattr(target, "_reviewer", ""),
                }
    return status
