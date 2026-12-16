"""Data figures for the IEEE report (v2 styling: serif fonts, exact IEEE widths, deck colours).
Every number is read from stats.json / stats_extra.json. Writes PDF (vector) + PNG into $FIG_OUT (default ./figures_v2).
Colours follow the presentation: RoCktNet orange, 7B teal, 32B blue (light = plain text, mid = structured,
dark = structured + table OCR)."""
import json
import os
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get('FIG_OUT', HERE / 'figures_v2'))  # the report uses ../../../report/figures
OUT.mkdir(parents=True, exist_ok=True)
S = json.loads((HERE / 'stats.json').read_text())
X = json.loads((HERE / 'stats_extra.json').read_text())
R = S['results']

FULL, COL = 7.16, 3.5
INK, QUIET, GRID = '#1a1a1a', '#5f5f5f', '#e6e6e6'
ORANGE = '#e8710a'
TEAL = ['#a9d9d0', '#4fb3a6', '#12806f']
BLUE = ['#b9cfee', '#5b8fd6', '#1f5fa8']
DEVC, TESTC = '#b0b0b0', '#1f5fa8'
plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['Times New Roman', 'STIXGeneral', 'DejaVu Serif'],
    'mathtext.fontset': 'stix', 'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8,
    'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.5,
    'axes.edgecolor': '#9a9a9a', 'axes.linewidth': 0.6, 'xtick.color': QUIET, 'ytick.color': QUIET,
    'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5,
    'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'axes.titlepad': 4,
    'savefig.dpi': 400, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02, 'pdf.fonttype': 42})


def val(run, method, fam, key):
    return R[run][f'{method}|{fam}'][key]


def clean(ax, axis='y'):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(axis=axis, color=GRID, lw=0.5, zorder=0)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / f'{name}.pdf')
    fig.savefig(OUT / f'{name}.png')
    plt.close(fig)


# ---------------------------------------------------------------- dataset
def fig_dataset():
    fam_name = {'bandgap': 'Bandgap ref.', 'ldo': 'LDO', 'lna': 'LNA', 'pa': 'Power amp.', 'ota': 'OTA',
                'op_amp': 'Op-amp', 'amplifier': 'Amplifier', 'dc_dc': 'DC-DC conv.', 'oscillator': 'Oscillator',
                'circulator': 'Circulator'}
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 1.85), gridspec_kw={'width_ratios': [1, 1.05, 1.05], 'wspace': 0.72})
    a, b, c = axes
    fams = sorted(S['famall'], key=lambda f: (S['famall'][f], f))
    dev = [S['dev']['fam'].get(f, 0) for f in fams]
    test = [S['test']['fam'].get(f, 0) for f in fams]
    y = range(len(fams))
    a.barh(y, dev, color=DEVC, height=0.66, zorder=3, label=f"dev ({S['dev']['n']})")
    a.barh(y, test, left=dev, color=TESTC, height=0.66, zorder=3, label=f"held-out ({S['test']['n']})")
    for i, (d, t) in enumerate(zip(dev, test)):
        a.text(d + t + 0.12, i, str(d + t), va='center', fontsize=7, color=INK)
    a.set_yticks(list(y)); a.set_yticklabels([fam_name[f] for f in fams], color=INK)
    a.set_xlim(0, 9.6); a.set_xticks([0, 2, 4, 6]); a.set_xlabel('papers'); clean(a, 'x')
    a.legend(frameon=False, loc='lower right', bbox_to_anchor=(1.0, 0.02), handlelength=1, borderaxespad=0)
    a.set_title(f"(a) 38 papers, {S['srcall']['ieee']} IEEE + {S['srcall']['arxiv']} arXiv")

    types = [('Stated objectives', 'nobj'), ('Test conditions', 'ntc'), ('Design variables', 'ndv'),
             ('Checklist entries', 'nchk'), ('Numeric values', 'nq')]
    dv = [S['dev'][k] for _, k in types]; tv = [S['test'][k] for _, k in types]
    y = range(len(types))
    b.barh(y, dv, color=DEVC, height=0.66, zorder=3)
    b.barh(y, tv, left=dv, color=TESTC, height=0.66, zorder=3)
    for i, (d, t) in enumerate(zip(dv, tv)):
        b.text(d + t + 10, i, f'{d + t}', va='center', fontsize=7, color=INK)
    b.set_yticks(list(y)); b.set_yticklabels([t for t, _ in types], color=INK)
    b.set_xlim(0, 850); b.set_xlabel('reference items'); clean(b, 'x')
    b.set_title(f"(b) {S['all_items']:,} verified reference items")

    rn = [('design_requirement', 'Design requirement'), ('reported_result_unspecified', 'Result, unspecified'),
          ('test_definition', 'Test definition'), ('reported_simulation', 'Simulated result'),
          ('implementation', 'Implementation constr.'), ('reported_measurement', 'Measured result')]
    tot = [S['dev']['roles'].get(k, 0) + S['test']['roles'].get(k, 0) for k, _ in rn]
    y = range(len(rn))
    c.barh(y, tot, color=['#7d7d7d'] * 5 + [BLUE[2]], height=0.66, zorder=3)
    for i, t in enumerate(tot):
        c.text(t + 6, i, str(t), va='center', fontsize=7, color=INK)
    c.set_yticks(list(y)); c.set_yticklabels([n for _, n in rn], color=INK)
    c.set_xlim(0, 450); c.set_xlabel('numeric values'); clean(c, 'x')
    c.set_title('(c) Role of the 701 numeric values')
    save(fig, 'figd_dataset')


# ---------------------------------------------------------------- main results
SYSTEMS = [('RoCktNet', None, None, ORANGE),
           ('7B plain', '7b_base', 'plain', TEAL[0]), ('7B structured', '7b_base', 'structured', TEAL[1]),
           ('7B + OCR', '7b_ocr', 'structured', TEAL[2]),
           ('32B plain', '32b_base', 'plain', BLUE[0]), ('32B structured', '32b_base', 'structured', BLUE[1]),
           ('32B + OCR', '32b_ocr', 'structured', BLUE[2])]
XS = [0, 1.35, 2.3, 3.25, 4.6, 5.55, 6.5]


def fig_main():
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.05), gridspec_kw={'width_ratios': [1.18, 1, 1], 'wspace': 0.32})
    panels = [('(a) Value recall', 'lenient_value_recall', 'recall', 'value_recall_ci95', True, 0.86),
              ('(b) Strict numeric F1', 'numeric', 'f1', 'strict_f1_ci95', False, 0.42),
              ('(c) Unsupported-claim rate (lower is better)', 'mechanical_unsupported_rate', 'precision', None, False, 0.82)]
    rk = val('32b_ocr', 'original_rocktnet', 'lenient_value_recall', 'recall')
    for ax, (title, fam, key, ci, with_rk, top) in zip(axes, panels):
        for (name, run, m, colr), x in zip(SYSTEMS, XS):
            if run is None and not with_rk:
                continue
            v = rk if run is None else val(run, m, fam, key)
            ax.bar(x, v, width=0.82, color=colr, zorder=3, lw=0)
            hi = v
            if ci and name in X['systems'] and ci in X['systems'][name]:
                lo, hi = X['systems'][name][ci]
                ax.errorbar(x, v, yerr=[[v - lo], [hi - v]], fmt='none', ecolor=INK, elinewidth=0.6, capsize=1.8,
                            capthick=0.6, zorder=4)
            ax.text(x, hi + top * 0.015, f'{v:.2f}'.lstrip('0'), ha='center', va='bottom', fontsize=6.6,
                    color=INK, weight='bold' if name == '32B + OCR' else 'normal',
                    bbox=dict(fc='white', ec='none', pad=0.15), zorder=5)
        if with_rk:
            ax.axhline(rk, color=ORANGE, lw=0.6, ls=(0, (3, 2)), zorder=2)
        ax.set_ylim(0, top); ax.set_title(title); clean(ax)
        ticks = ([0] if with_rk else []) + [2.3, 5.55]
        ax.set_xticks(ticks)
        ax.set_xticklabels((['RoCktNet'] if with_rk else []) + ['Ours 7B', 'Ours 32B'])
        for t in ax.get_xticklabels():
            t.set_color({'RoCktNet': ORANGE, 'Ours 7B': TEAL[2], 'Ours 32B': BLUE[2]}[t.get_text()]); t.set_fontweight('bold')
        ax.tick_params(axis='x', length=0)
        ax.set_xlim(-0.6 if with_rk else 0.75, 7.1)
    hs = [(Patch(fc=TEAL[k], lw=0), Patch(fc=BLUE[k], lw=0)) for k in range(3)]
    from matplotlib.legend_handler import HandlerTuple
    fig.legend(handles=hs, labels=['plain text layer (control)', 'structured evidence', 'structured + table OCR'],
               handler_map={tuple: HandlerTuple(ndivide=None, pad=0)}, ncol=3, frameon=False, loc='lower center',
               bbox_to_anchor=(0.5, -0.07), handlelength=2.2, columnspacing=1.8)
    save(fig, 'figm_main_results')


# ---------------------------------------------------------------- per paper
def fig_per_paper():
    pp = S['per_paper']
    ids = sorted(pp, key=lambda p: pp[p]['32b_ocr'])
    fig, ax = plt.subplots(figsize=(COL, 3.9))
    for i, p in enumerate(ids):
        d = pp[p]
        if p == 'dcdc_jssc2016_zhang':
            ax.axhspan(i - 0.5, i + 0.5, color='#fff1c9', zorder=0, lw=0)
        lo, hi = min(d['rocktnet'], d['32b_ocr'], d['7b_ocr']), max(d['rocktnet'], d['32b_ocr'], d['7b_ocr'])
        ax.plot([lo, hi], [i, i], color='#d4d4d4', lw=0.8, zorder=1)
        ax.scatter(d['rocktnet'], i, s=11, color=ORANGE, zorder=3, lw=0, label='RoCktNet' if i == 0 else None)
        ax.scatter(d['7b_ocr'], i, s=11, marker='D', color=TEAL[2], zorder=3, lw=0, label='Ours, 7B + OCR' if i == 0 else None)
        ax.scatter(d['32b_ocr'], i, s=15, color=BLUE[2], zorder=4, lw=0, label='Ours, 32B + OCR' if i == 0 else None)
    lab = [(p.replace('dcdc_jssc2016_zhang', 'zhang (Sec. II-G)')) + f" ({pp[p]['nq']})" for p in ids]
    ax.set_yticks(range(len(ids))); ax.set_yticklabels(lab, fontsize=5.6, color=INK)
    ax.set_ylim(-0.7, len(ids) - 0.3); ax.set_xlim(-0.02, 1.02)
    ax.xaxis.set_major_formatter(mt.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel('value recall per held-out paper'); clean(ax, 'x')
    ax.legend(frameon=True, framealpha=0.95, edgecolor='none', loc='lower right', handletextpad=0.2, borderpad=0.3)
    save(fig, 'figp_per_paper')


# ---------------------------------------------------------------- fields + fate
def fig_fields():
    fields = [('Circuit type', 'circuit_family'), ('Missing info', 'missing_info'), ('Topology', 'topology'),
              ('Function', 'function'), ('Design variables', 'design_variables'), ('Objectives', 'objectives'),
              ('Test conditions', 'test_conditions')]
    fig = plt.figure(figsize=(COL, 2.75))
    gs = fig.add_gridspec(2, 1, height_ratios=[3.1, 1], hspace=0.62)
    a = fig.add_subplot(gs[0]); b = fig.add_subplot(gs[1])
    y0 = list(range(len(fields)))[::-1]; h = 0.27
    for j, (lab, run, m, c) in enumerate([('32B, plain text', '32b_base', 'plain', BLUE[0]),
                                          ('32B, structured', '32b_base', 'structured', BLUE[1]),
                                          ('32B, structured + OCR', '32b_ocr', 'structured', BLUE[2])]):
        a.barh([y + (1 - j) * h for y in y0], [val(run, m, f, 'f1') for _, f in fields], height=h, color=c,
               label=lab, zorder=3, lw=0)
    for y, (_, f) in zip(y0, fields):
        v = val('32b_ocr', 'structured', f, 'f1')
        a.text(v + 0.012, y - h, f'{v:.2f}', va='center', fontsize=6.6, color=INK)
    a.set_yticks(y0); a.set_yticklabels([n for n, _ in fields], color=INK)
    a.set_xlim(0, 1.12); a.set_xlabel('F1 (held-out)'); clean(a, 'x')
    a.legend(frameon=False, loc='lower right', fontsize=6.6, handlelength=1, borderaxespad=0)
    a.set_title('(a) Descriptive fields')
    f = S['fate32']; tot = sum(f.values()); left = 0
    for name, n, c, tc in [('exact match', f['exact'], BLUE[2], 'white'),
                           ('found, one detail off', f['found_detail_off'], BLUE[0], INK),
                           ('never extracted', f['not_found'], '#d9d9d9', INK)]:
        b.barh(0, n / tot, left=left, color=c, height=0.62, edgecolor='white', lw=1)
        b.text(left + n / tot / 2, 0, f'{name}\n{n} ({n / tot:.0%})', ha='center', va='center', fontsize=6.6, color=tc)
        left += n / tot
    b.set_xlim(0, 1); b.set_ylim(-0.45, 0.45); b.axis('off')
    d = S['detail32']
    b.set_title(f'(b) Fate of the {tot} held-out values (32B + OCR)', pad=3)
    b.text(0.5, -0.58, f"detail off: name {d['no_prediction_with_name']}, role {d['role']}, conditions {d['conditions']}, "
           f"value {d['value']}, operator {d['operator']}", transform=b.transData, fontsize=6.4, color=QUIET, va='top', ha='center')
    save(fig, 'figf_fields')


if __name__ == '__main__':
    fig_dataset(); fig_main(); fig_per_paper(); fig_fields()
    print('ok', sorted(p.name for p in OUT.glob('fig[dmpf]_*')))
