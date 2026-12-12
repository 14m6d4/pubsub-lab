"""Run: python test_tuition.py. Checks that a duplicate notification is counted once, also after a restart."""
import importlib
import os
import tempfile

os.chdir(tempfile.mkdtemp())
import tuition  # noqa: E402

tb = {"id": "abc", "ma_sv": "SV001", "ma_mon": "INT3105", "so_tin_chi": 3}
tuition.handle(tb)
tuition.handle(tb)
assert tuition.credits == {"SV001": 3}, tuition.credits

importlib.reload(tuition)  # simulate a restart: state comes back from the file
tuition.handle(tb)
assert tuition.credits == {"SV001": 3}, tuition.credits
print("OK")
