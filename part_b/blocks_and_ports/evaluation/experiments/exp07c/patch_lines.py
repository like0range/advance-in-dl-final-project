"""Allow OpenCV line arrays with either (1,4) or (4,) coordinates."""

from pathlib import Path

p = Path("runs/exp07c-runtime/repo/code/info-extraction-pipeline/step1_component_line_detection.py")
old = "x1, y1, x2, y2 = ln[0]"
new = "x1, y1, x2, y2 = np.asarray(ln).reshape(4)"
src = p.read_text()
if new not in src:
    if src.count(old) != 1:
        raise RuntimeError("Unexpected upstream revision")
    patched = src.replace(old, new)
    compile(patched, str(p), "exec")
    p.write_text(patched)
