"""Entry point for the held-out runs: parta.run unchanged, with one rendering fix for the Markdown brief.

Why: held-out 7B job 12458635 crashed in export_brief_v2._qty on a quantity whose value is a one-element list
([-2.5]); the brief formatter assumed every list has two ends. design_task.json and validation.json (the scored
outputs) were already written; only design_brief.md failed. export_brief_v2.py and run.py are hashed by the frozen
protocol, so they are NOT edited: this wrapper replaces only the brief's quantity formatter at runtime. Nothing that
is scored (Stage N/D/C, assembly, evaluation) changes. The rest of _qty is copied verbatim.

    python -m parta.run_heldout <same arguments as parta.run>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parta import export_brief_v2, run  # noqa: E402


def _value_text(v):
    if isinstance(v, list):
        if len(v) == 2:
            return f"{v[0]} to {v[1]}"
        return ', '.join(str(x) for x in v) if v else ''
    return v


def _qty(q):
    value = _value_text(q['value'])
    op = '' if q['operator'] in ('=', 'range') else q['operator'] + ' '
    line = f"- **{q['name']}** {op}{value} {q['unit'] or ''}".rstrip()
    if q.get('conditions'):
        line += f" (conditions: {q['conditions']})"
    if q.get('statistics'):
        line += f" (statistics: {q['statistics']})"
    if q['status'] != 'supported':
        line += f" **[{q['status']}: {', '.join(q.get('review_flags', []))}]**"
    return line + f"  \n  Evidence: {export_brief_v2._cite(q)}"


export_brief_v2._qty = _qty

if __name__ == '__main__':
    run.main()
