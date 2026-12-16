"""Figures for the Part A report. Every number is read from stats.json (computed from the evaluation CSVs)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.legend_handler
import matplotlib.ticker
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = Path(__file__).resolve().parent
FIG = HERE / 'figures'
FIG.mkdir(exist_ok=True)
S = json.loads((HERE / 'stats.json').read_text())
R = S['results']
X = json.loads((HERE / 'stats_extra.json').read_text())

INK, QUIET, GRID, GREY = '#191919', '#666666', '#e3e3e3', '#9a9a9a'
BLUE, ORANGE = '#257de0', '#f47230'
B3 = ['#a8cbf3', '#5fa0ea', BLUE]       # 32B: plain, structured, +OCR (light -> dark)
O3 = ['#fbc6a9', '#f7995f', ORANGE]     # 7B
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'axes.edgecolor': '#bdbdbd', 'axes.linewidth': 0.8,
                     'axes.labelcolor': INK, 'xtick.color': QUIET, 'ytick.color': QUIET, 'text.color': INK,
                     'axes.titlesize': 9.5, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left',
                     'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.04})


def val(run, method, fam, key):
    return R[run][f'{method}|{fam}'][key]


def save(fig, name):
    fig.savefig(FIG / f'{name}.png')
    fig.savefig(FIG / f'{name}.pdf')
    plt.close(fig)


def clean(ax, grid_axis='y'):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


# ---------------- Fig. 1: pipeline ----------------
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(7.0, 3.1))
    ax.set_xlim(0, 143); ax.set_ylim(-12, 45); ax.axis('off')
    styles = {'data': ('#f2f2f2', GREY), 'model': ('#dcebfb', BLUE), 'code': ('#ffffff', INK), 'new': ('#fde3d3', ORANGE)}

    def box(x, y, w, h, title, body, kind):
        fc, ec = styles[kind]
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3,rounding_size=1.2', fc=fc, ec=ec,
                                    lw=1.6 if kind == 'new' else 1.0))
        ax.text(x + w / 2, y + h - 1.8, title, ha='center', va='top', fontsize=6.8, weight='bold')
        ax.text(x + w / 2, y + h - 5.6, body, ha='center', va='top', fontsize=5.8, color=QUIET, linespacing=1.3)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=8, lw=0.9, color='#555555',
                                     shrinkA=0, shrinkB=0))

    box(0.5, 14, 14.5, 14, 'Paper PDF', 'IEEE JSSC /\nTCAS-I, arXiv', 'data')
    box(17.5, 14, 23, 14, '1  Parse', 'Docling: text blocks,\nsections, captions,\ntables, figure crops', 'data')
    box(45, 30, 30, 14, '2  Numeric claims', 'VLM, one page at a time\n(text + up to 2 images):\nvalue, unit, role, quote', 'model')
    box(45, 14, 30, 13, '3  Descriptive fields', 'VLM, once per paper:\ntype, topology, objectives', 'model')
    box(45, -2, 30, 14, '4  Table OCR', 'crop table image, EasyOCR,\nfind "This work" column,\nVLM reads that column', 'new')
    box(80, 14, 29, 14, '5  Grounding checks', 'code: quote on page,\nvalue printed in quote,\nunit valid, no citations', 'code')
    box(113, 14, 19, 14, '6  Assemble', 'code: SI units,\nroles, merging,\nchecklist, schema', 'code')
    ax.text(138.5, 24, 'design\ntask\n.json', ha='center', va='center', fontsize=6.4, weight='bold')
    ax.text(138.5, 16.5, 'brief\n+ audit', ha='center', va='center', fontsize=5.8, color=QUIET)
    arrow(15.6, 21, 17.2, 21)
    arrow(41.1, 23, 44.7, 36); arrow(41.1, 21, 44.7, 21); arrow(41.1, 19, 44.7, 6)
    arrow(75.3, 36, 79.7, 24); arrow(75.3, 21, 79.7, 21); arrow(75.3, 6, 79.7, 17)
    arrow(109.3, 21, 112.7, 21); arrow(132.3, 21, 133.4, 21)
    for i, (k, lab) in enumerate([('data', 'data preparation'), ('model', 'Qwen2.5-VL (proposes)'),
                                  ('code', 'deterministic code (verifies)'), ('new', 'added in this work')]):
        fc, ec = styles[k]
        x = [6, 38, 74, 112][i]; yy = -11
        ax.add_patch(FancyBboxPatch((x, yy), 2.2, 2.6, boxstyle='round,pad=0.1', fc=fc, ec=ec, lw=1))
        ax.text(x + 3.6, yy + 1.3, lab, va='center', fontsize=6.0, color=QUIET)
    save(fig, 'fig1_pipeline')


# ---------------- Fig. 2: dataset ----------------
def fig_dataset():
    fam_name = {'bandgap': 'Bandgap ref.', 'ldo': 'LDO', 'lna': 'LNA', 'pa': 'Power amp.', 'ota': 'OTA', 'op_amp': 'Op-amp',
                'amplifier': 'Amplifier', 'dc_dc': 'DC-DC conv.', 'oscillator': 'Oscillator', 'circulator': 'Circulator'}
    fams = sorted(S['famall'], key=lambda f: S['famall'][f])
    dev = [S['dev']['fam'].get(f, 0) for f in fams]; test = [S['test']['fam'].get(f, 0) for f in fams]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={'width_ratios': [1, 1.15], 'wspace': 0.55})
    y = range(len(fams))
    a.barh(y, dev, color=GREY, height=0.62, edgecolor='white', lw=1, label=f"dev ({S['dev']['n']})", zorder=3)
    a.barh(y, test, left=dev, color=BLUE, height=0.62, edgecolor='white', lw=1, label=f"held-out ({S['test']['n']})", zorder=3)
    for i, (d, t) in enumerate(zip(dev, test)):
        a.text(d + t + 0.15, i, str(d + t), va='center', fontsize=7.5)
    a.set_yticks(list(y)); a.set_yticklabels([fam_name[f] for f in fams], color=INK)
    a.set_xlabel('papers'); clean(a, 'x'); a.set_xlim(0, 7.4)
    a.legend(frameon=False, loc='lower right', fontsize=7.3)
    a.set_title(f"(a) 38 papers: {S['srcall']['ieee']} IEEE + {S['srcall']['arxiv']} arXiv")
    # item types
    types = [('Numeric values', 'nq'), ('Checklist (stated / not)', 'nchk'), ('Design variables', 'ndv'),
             ('Test conditions', 'ntc'), ('Stated objectives', 'nobj')]
    types = types[::-1]
    dv = [S['dev'][k] for _, k in types]; tv = [S['test'][k] for _, k in types]
    y = range(len(types))
    b.barh(y, dv, color=GREY, height=0.62, edgecolor='white', lw=1, zorder=3)
    b.barh(y, tv, left=dv, color=BLUE, height=0.62, edgecolor='white', lw=1, zorder=3)
    for i, (d, t) in enumerate(zip(dv, tv)):
        b.text(d + t + 8, i, f'{d + t}', va='center', fontsize=7.5)
    b.set_yticks(list(y)); b.set_yticklabels([t for t, _ in types], color=INK)
    b.set_xlabel('reference items'); clean(b, 'x'); b.set_xlim(0, 820)
    b.set_title(f"(b) {S['all_items']:,} human-verified reference items")
    save(fig, 'fig2_dataset')


# ---------------- Fig. 3: main held-out results ----------------
def fig_main():
    systems = [('RoCktNet', None, None, GREY),
               ('7B plain', '7b_base', 'plain', O3[0]), ('7B structured', '7b_base', 'structured', O3[1]), ('7B + OCR', '7b_ocr', 'structured', O3[2]),
               ('32B plain', '32b_base', 'plain', B3[0]), ('32B structured', '32b_base', 'structured', B3[1]), ('32B + OCR', '32b_ocr', 'structured', B3[2])]
    xs = [0, 1.4, 2.4, 3.4, 4.8, 5.8, 6.8]
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.75), gridspec_kw={'width_ratios': [1.25, 1, 1], 'wspace': 0.38})
    panels = [('(a) Value recall, 95% CI', 'lenient_value_recall', 'recall', True),
              ('(b) Strict numeric F1, 95% CI', 'numeric', 'f1', False),
              ('(c) Unsupported claims (lower = better)', 'mechanical_unsupported_rate', 'precision', False)]
    for ax, (title, fam, key, with_rkt) in zip(axes, panels):
        for (name, run, method, c), x in zip(systems, xs):
            if run is None:
                if not with_rkt:
                    continue
                v = val('32b_ocr', 'original_rocktnet', 'lenient_value_recall', 'recall')
            else:
                v = val(run, method, fam, key)
            ax.bar(x, v, width=0.86, color=c, zorder=3)
            ci = {'lenient_value_recall': 'value_recall_ci95', 'numeric': 'strict_f1_ci95'}.get(fam)
            top = v
            if ci and ci in X['systems'].get(name, {}):
                lo, hi = X['systems'][name][ci]
                ax.plot([x, x], [lo, hi], color=INK, lw=0.8, zorder=4)
                ax.plot([x - 0.14, x + 0.14], [hi, hi], color=INK, lw=0.8, zorder=4)
                ax.plot([x - 0.14, x + 0.14], [lo, lo], color=INK, lw=0.8, zorder=4)
                top = hi
            ax.text(x, top + 0.012, f'{v:.2f}'.lstrip('0'), ha='center', va='bottom', fontsize=6.8,
                    weight='bold' if name == '32B + OCR' else 'normal')
        ax.set_title(title, fontsize=7.8)
        clean(ax); ax.set_ylim(0, 0.86 if fam != 'numeric' else 0.42)
        sel = [(n, x) for (n, r, m, c), x in zip(systems, xs) if with_rkt or r is not None]
        sel = [x for (n, r, m, c), x in zip(systems, xs) if with_rkt or r is not None]
        ax.set_xticks([0, 2.4, 5.8] if with_rkt else [2.4, 5.8]); ax.set_xticklabels(['RoCktNet', '7B', '32B'] if with_rkt else ['7B', '32B'], fontsize=7.5)
        for t in ax.get_xticklabels():
            t.set_color({'7B': ORANGE, '32B': BLUE}.get(t.get_text(), QUIET)); t.set_fontweight('bold')
        ax.tick_params(axis='x', length=0)
    axes[0].axhline(val('32b_ocr', 'original_rocktnet', 'lenient_value_recall', 'recall'), color=GREY, lw=0.8, ls='--', zorder=2)
    from matplotlib.patches import Patch
    hs = [Patch(fc=O3[k], ec='none') for k in range(3)] + [Patch(fc=B3[k], ec='none') for k in range(3)]
    fig.legend(handles=[(hs[k], hs[k + 3]) for k in range(3)], labels=['plain text (control)', 'structured evidence', 'structured + table OCR'],
               handler_map={tuple: matplotlib.legend_handler.HandlerTuple(ndivide=None, pad=0)}, ncol=3, frameon=False,
               loc='lower center', bbox_to_anchor=(0.5, -0.08), fontsize=7.3, handlelength=2.4)
    save(fig, 'fig3_main_results')


# ---------------- Fig. 4: per-paper ----------------
def fig_per_paper():
    pp = S['per_paper']
    ids = sorted(pp, key=lambda p: pp[p]['32b_ocr'])
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    for i, p in enumerate(ids):
        d = pp[p]
        lo, hi = min(d['rocktnet'], d['32b_ocr'], d['7b_ocr']), max(d['rocktnet'], d['32b_ocr'], d['7b_ocr'])
        if p == 'dcdc_jssc2016_zhang':
            ax.axhspan(i - 0.5, i + 0.5, color='#fff2cc', zorder=0)
        ax.plot([lo, hi], [i, i], color='#d0d0d0', lw=1.2, zorder=1)
        ax.scatter(d['rocktnet'], i, s=26, color=GREY, zorder=3, label='RoCktNet' if i == 0 else None)
        ax.scatter(d['7b_ocr'], i, s=26, marker='D', color=ORANGE, zorder=3, label='Ours, 7B + OCR' if i == 0 else None)
        ax.scatter(d['32b_ocr'], i, s=34, color=BLUE, zorder=4, label='Ours, 32B + OCR' if i == 0 else None)
    labels = [p.replace('dcdc_jssc2016_zhang', 'dcdc_jssc2016_zhang (worked example)') + f"  (n={pp[p]['nq']})" for p in ids]
    ax.set_yticks(range(len(ids))); ax.set_yticklabels(labels, fontsize=6.3, color=INK)
    ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.6, len(ids) - 0.4)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel('value recall per paper (share of the paper\'s reference values found with the right unit)')
    clean(ax, 'x')
    ahead = sum(pp[p]['32b_ocr'] > pp[p]['rocktnet'] for p in pp)
    ax.set_title(f'32B + OCR finds more reference values than RoCktNet on {ahead} of {len(pp)} held-out papers')
    ax.legend(frameon=False, loc='lower right', fontsize=7.5)
    save(fig, 'fig5_per_paper')


# ---------------- Fig. 5: per-field F1 + where values went ----------------
def fig_fields():
    fields = [('Circuit type', 'circuit_family'), ('Topology', 'topology'), ('Missing info', 'missing_info'),
              ('Function', 'function'), ('Design variables', 'design_variables'), ('Objectives', 'objectives'),
              ('Test conditions', 'test_conditions')]
    fig = plt.figure(figsize=(7.0, 3.3))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.35, 1], height_ratios=[1, 0.001], wspace=0.45)
    a = fig.add_subplot(gs[0, 0]); b = fig.add_subplot(gs[0, 1])
    y0 = range(len(fields))[::-1]
    h = 0.26
    for j, (lab, run, m, c) in enumerate([('32B plain', '32b_base', 'plain', B3[0]), ('32B structured', '32b_base', 'structured', B3[1]),
                                          ('32B + OCR', '32b_ocr', 'structured', B3[2])]):
        vs = [val(run, m, f, 'f1') for _, f in fields]
        a.barh([y + (1 - j) * h for y in y0], vs, height=h, color=c, label=lab, zorder=3)
    for y, (_, f) in zip(y0, fields):
        a.text(val('32b_ocr', 'structured', f, 'f1') + 0.015, y - h, f"{val('32b_ocr', 'structured', f, 'f1'):.2f}", va='center', fontsize=6.6)
    a.set_yticks(list(y0)); a.set_yticklabels([n for n, _ in fields], color=INK)
    a.set_xlim(0, 1.08); a.set_xlabel('F1 (held-out, 27 papers)'); clean(a, 'x')
    a.legend(frameon=False, fontsize=6.8, loc='lower right')
    a.set_title('(a) Descriptive fields, same 32B model')
    f = S['fate32']; tot = sum(f.values())
    parts = [('exact match', f['exact'], BLUE), ('found, one\ndetail off', f['found_detail_off'], B3[0]), ('not\nextracted', f['not_found'], '#d6d6d6')]
    left = 0
    for name, n, c in parts:
        b.barh(0, n / tot, left=left, color=c, height=0.5, edgecolor='white', lw=1.5)
        b.text(left + n / tot / 2, 0, f'{n / tot:.0%}', ha='center', va='center', fontsize=8.5, weight='bold',
               color='white' if c == BLUE else INK)
        b.text(left + n / tot / 2, -0.42, name, ha='center', va='top', fontsize=6.8, color=QUIET)
        left += n / tot
    d = S['detail32']; dn = sum(d.values())
    reason = [('name differs', d.get('no_prediction_with_name', 0)), ('role', d.get('role', 0)), ('conditions', d.get('conditions', 0)),
              ('value / range', d.get('value', 0)), ('operator', d.get('operator', 0))]
    txt = '\n'.join(f'{k}: {v}' for k, v in reason)
    b.text(0.36, 0.48, f'"one detail off" ({dn} values):\n' + txt, fontsize=6.6, color=QUIET, va='bottom')
    b.set_xlim(0, 1); b.set_ylim(-1.3, 1.6); b.axis('off')
    b.set_title(f'(b) Fate of the {tot} held-out values\n(32B + OCR)', fontsize=8.5, loc='center')
    save(fig, 'fig6_fields_and_errors')


# ---------------- Fig. 6: OCR effect (dev decision + held-out confirmation) ----------------
def fig_ocr():
    fig, axes = plt.subplots(2, 2, figsize=(7.0, 3.6), gridspec_kw={'wspace': 0.55, 'hspace': 0.55})
    cols = [('Dev, 11 papers', [('7B', 'dev7_t0', 'dev7_t1', ORANGE), ('32B', 'dev32_t0', 'dev32_t1', BLUE)]),
            ('Held-out, 27 papers', [('7B', '7b_base', '7b_ocr', ORANGE), ('32B', '32b_base', '32b_ocr', BLUE)])]
    metrics = [('value recall', 'lenient_value_recall', 'recall', (0.2, 0.75)), ('strict numeric F1', 'numeric', 'f1', (0.1, 0.42))]
    for r, (mname, fam, key, ylim) in enumerate(metrics):
        for c, (title, rows) in enumerate(cols):
            ax = axes[r][c]
            for lab, r0, r1, colr in rows:
                v0, v1 = val(r0, 'structured', fam, key), val(r1, 'structured', fam, key)
                ax.plot([0, 1], [v0, v1], color=colr, marker='o', ms=4.5, lw=1.6)
                ax.text(1.08, v1, f'{lab}: {v1:.3f} ({v1 - v0:+.3f})', va='center', fontsize=6.8, color=INK)
                ax.text(-0.08, v0, f'{v0:.3f}', va='center', ha='right', fontsize=6.6, color=QUIET)
            ax.set_xlim(-0.45, 2.0); ax.set_ylim(*ylim)
            ax.set_xticks([0, 1]); ax.set_xticklabels(['structured', '+ table OCR'], color=INK, fontsize=7)
            clean(ax); ax.spines['bottom'].set_visible(False); ax.tick_params(axis='x', length=0)
            ax.set_title(f'({"ab"[c] if r == 0 else "cd"[c]}) {title}: {mname}', fontsize=7.4)
    save(fig, 'fig4_ocr_effect')


if __name__ == '__main__':
    fig_pipeline(); fig_dataset(); fig_main(); fig_per_paper(); fig_fields(); fig_ocr()
    print('ok', sorted(p.name for p in FIG.iterdir()))
