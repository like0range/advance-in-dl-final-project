"""Rebuild the two notebooks from readable, versionable cell sources."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent


def md(text):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text):
    return nbf.v4.new_code_cell(text.strip())


def write(name, cells, kernel='python3', display='Python 3'):
    notebook = nbf.v4.new_notebook(cells=cells)
    notebook.metadata.kernelspec = {'display_name': display, 'language': 'python', 'name': kernel}
    notebook.metadata.language_info = {'name': 'python', 'version': '3.11'}
    nbf.validate(notebook)
    nbf.write(notebook, ROOT / name)


write('00_Setup.ipynb', [
md('''# RoCktNet Part A environment setup

Run this once in your Northeastern **GPU JupyterLab** session using a Python
3.10, 3.11 or 3.12 kernel. Use one A100 and put this project in a writable project
or scratch directory with at least 50 GB free for dependencies and model files.
This creates a separate environment; the existing lab kernels are preserved.
'''),
code('''from pathlib import Path
import sys, subprocess, shutil
root = Path.cwd()
if not (root / 'setup_environment.py').exists():
    candidates = list(root.glob('RoCktNet_PartA_Starter/setup_environment.py'))
    assert candidates, 'Open this notebook from the extracted project folder.'
    root = candidates[0].parent
print('Project folder:', root)
print('Bootstrap interpreter:', sys.executable)
print('Free filesystem space (GiB):', round(shutil.disk_usage(root).free / 2**30, 1))
print('Check your personal/project quota separately if this is a shared filesystem.')
assert (3, 10) <= sys.version_info[:2] <= (3, 12)
subprocess.run(['nvidia-smi'], check=True)'''),
md('''## Install the project environment

The following cell prints package-installation progress. The first install can
take several minutes. The new kernel is registered at the end. Keep this folder
on persistent project storage or approved scratch storage across GPU sessions.
'''),
code('''subprocess.run([sys.executable, str(root / 'setup_environment.py')], cwd=root, check=True)'''),
md('''## Continue in the experiment notebook

Open `01_PartA_Experiments.ipynb`. Choose **Kernel > Change Kernel > RoCktNet Part A
(Python)**. If it does not appear immediately, refresh JupyterLab's browser tab.
Start at section 1. The experiment notebook checks the interpreter and GPU.
''')])


write('01_PartA_Experiments.ipynb', [
md('''# Part A: Evidence-grounded circuit design tasks

**Vikram Verma | Pilot for the December 3, 2026 discussion**

Run sections in order using **RoCktNet Part A (Python)** on the A100.
The model is pretrained Qwen2.5-VL-7B-Instruct. The experiment changes document
input preparation and evaluates extraction. It does not train or fine-tune Qwen.

Original RoCktNet is an additional starting-point reference. The controlled
comparison is **Qwen plain text versus Docling + Qwen**, using the same model,
extraction prompt, schema and decoding settings. Tables and figure context are
the combined intervention.
'''),
md('''## 1. Check the kernel and GPU

Save this output as the environment screenshot. The printed interpreter should
be inside this project's `.venv` and CUDA should be available.
'''),
code('''from pathlib import Path
import os, sys, json, subprocess
root = Path.cwd()
if not (root / 'part_a.py').exists():
    root = root / 'RoCktNet_PartA_Starter'
assert (root / 'part_a.py').exists(), 'Open the extracted project folder.'
os.chdir(root)
sys.path.insert(0, str(root))
import part_a as a
a.configure_cache()
import pandas as pd
from IPython.display import display, Markdown, Image, clear_output
env = a.environment_report()
print(json.dumps(env, indent=2))
assert env['cuda_available'], 'Choose the project kernel inside an allocated GPU session.'
assert env['packages']['transformers'] == '4.51.3', 'Select the project kernel created by 00_Setup.ipynb.'
assert env['packages']['docling'] == '2.31.0', 'Select the project kernel created by 00_Setup.ipynb.'
subprocess.run(['nvidia-smi'], check=True)'''),
md('''## 2. Download and inspect the six-paper pilot

Two development papers, four held-out papers. The 47 seed reference facts are
drafts to verify against the source PDFs. The downloaded PDFs total 33 pages.
The additional papers are open-access pilot candidates, not the course's
original PA/LNA example PDFs. Keep development and test papers separate.
'''),
code('''a.download_papers()
corpus = pd.DataFrame(a.papers())
display(corpus[['paper_id', 'family', 'split', 'title', 'source_url']])
print('Development:', len(a.papers('dev')), '| Held out:', len(a.papers('test')))'''),
md('''## 3. Reproduce the original RoCktNet extractor

The pinned upstream extractor runs without its circuit-detection weights.
Its JSON differs from our task schema. This audit records output completeness;
it is not an extraction-accuracy score.
'''),
code('''a.run_original(split='all')
original = pd.read_csv(root / 'results/original_baseline_audit.csv')
display(original[['paper_id', 'split', 'objective_present', 'figures_detected', 'technology', 'key_spec_count']])
print('Empty design-purpose fields:', int((original.objective_present == False).sum()), '/', len(original))
print('Papers with no detected figures:', int((original.figures_detected == 0).sum()), '/', len(original))'''),
md('''## 4. Prepare plain text and Docling evidence

Docling reconstructs paragraphs and tables and saves figure crops. Each source
has an identifier and a PDF page. Native-text PDF OCR is disabled for this pilot.
Preparation uses CPU so its models do not occupy Qwen's GPU memory. The first
conversion downloads Docling model assets. Each paper is cached after success.
'''),
code('''a.prepare(split='all', max_pages=12, with_docling=True)
preparation = []
for paper in a.papers():
    for method in ['plain', 'structured']:
        path = root / 'data/prepared' / paper['paper_id'] / (method + '.json')
        assert path.exists(), f'Preparation failed. Read data/prepared/{paper["paper_id"]}/{method}_failure.json'
        pack = a.load_json(path)
        preparation.append({'paper_id': paper['paper_id'], 'method': method,
                            'sources': len(pack['sources']), 'pages': pack['included_pages'],
                            'tables': pack.get('tables_detected'), 'figures': pack.get('figures_detected'),
                            'seconds': pack['seconds']})
display(pd.DataFrame(preparation))'''),
md('''## 5. Inspect the evidence and reference annotations

Use the widget to view a source PDF page and that paper's seed reference fields.
Review values, units, roles, conditions, and acceptable pages before running
held-out extraction. Edit `data/gold/<paper_id>.json` when required. The CSV is a
viewing copy. Make the chosen metric families exhaustive for the proposed
circuit. Unannotated valid facts would otherwise be scored as false positives.
'''),
code('''import ipywidgets as widgets
import fitz
paper_choice = widgets.Dropdown(options=[p['paper_id'] for p in a.papers()], description='Paper')
page_choice = widgets.IntSlider(value=1, min=1, max=4, description='PDF page')
reference_view = widgets.Output()
def show_reference(change=None):
    paper = next(p for p in a.papers() if p['paper_id'] == paper_choice.value)
    with fitz.open(root / paper['pdf']) as pdf:
        page_choice.max = len(pdf)
        with reference_view:
            clear_output(wait=True)
            reference = a.load_json(root / 'data/gold' / (paper['paper_id'] + '.json'))
            display(pd.DataFrame(reference['facts'])[['gold_id','name','value','unit','role','operator','condition_patterns','acceptable_pages']])
            display(Image(data=pdf[page_choice.value-1].get_pixmap(dpi=110).tobytes('png')))
paper_choice.observe(show_reference, names='value')
page_choice.observe(show_reference, names='value')
display(widgets.HBox([paper_choice, page_choice]), reference_view)
show_reference()'''),
md('''## 6. One-paper smoke run, both Qwen conditions

This is a development case. The first model load downloads about 16 GB of
weights. Both conditions use the same loaded model. Inspect the actual responses
and failure logs before starting the full pilot.
'''),
code('''a.run_qwen(split='dev', only=['ota_2508_05499'], methods=('plain','structured'),
           max_images=3, max_new_tokens=6144)'''),
md('''## 7. Inspect a task and its design brief

For the OTA, check that the supply is 0.6 V, the process is 180 nm, and reported
performance stays separate from design requirements. Check which load applies
to each bandwidth result. Missing PDK or simulation inputs should stay missing.
These checks come from the source paper, not an assumed model improvement.
'''),
code('''paper_id = 'ota_2508_05499'
for method in ['plain','structured']:
    folder = root / 'results' / ('qwen_' + method) / paper_id
    provenance = a.load_json(folder / 'provenance.json')
    print(method, provenance['status'], '| elapsed', provenance['seconds'], 's')
    if (folder / 'task.json').exists():
        task = a.load_json(folder / 'task.json')
        display(pd.DataFrame(task['facts']).reindex(columns=['name','value','unit','role','conditions']))
        print('Validation:', a.load_json(folder / 'validation.json'))
    else:
        print(provenance.get('error'))
structured_brief = root / 'results/qwen_structured' / paper_id / 'design_brief.md'
if structured_brief.exists():
    display(Markdown(structured_brief.read_text()))'''),
md('''## 8. Complete both development papers

Existing attempts with the same settings are skipped. Make any prompt/schema
changes using development papers only, keeping old experiment results in a
separate folder. The settings must be fixed before the held-out run.
'''),
code('''a.run_qwen(split='dev', methods=('plain','structured'), max_images=3, max_new_tokens=6144)
dev_rows, dev_summary = a.evaluate(split='dev', require_frozen=False)
display(pd.DataFrame(dev_rows))
display(pd.DataFrame(dev_summary))'''),
md('''## 9. Freeze reviewed annotations and the test protocol

After reviewing the reference fields and fixing extraction settings using the
development papers, run this cell with the reviewer's name. It records hashes
of annotations, corpus, prompt, schema and code. Gold is never sent to Qwen.
If references are incomplete, complete them now before viewing test predictions.
'''),
code('''REVIEWER = 'Vikram Verma'  # Run after you have reviewed the reference source pages.
protocol = a.freeze_protocol(reviewer=REVIEWER, max_pages=12, max_images=3, max_new_tokens=6144)
print(json.dumps(protocol, indent=2))'''),
md('''## 10. Run the four held-out papers

This runs eight attempts, two conditions per paper. Leave the cell running;
each finished attempt is saved immediately. Reopen the same folder after a
session timeout. An interrupted attempt is restarted and completed attempts
are skipped. Failed attempts retain their logs. To deliberately rerun one,
use `only=[paper_id], force=True` after checking its error.
'''),
code('''a.run_qwen(split='test', methods=('plain','structured'), max_images=3, max_new_tokens=6144)'''),
md('''## 11. Per-paper and pooled pilot scores

These are preliminary automatic matches for the predeclared core metric names,
not the complete schema. TP means a matched reference, FP an unmatched evaluated
prediction, FN a missed reference. Matching checks units, role, conditions and
evidence page. Review `matching_audit_test.csv` against the PDFs before quoting
F1 in the discussion. Check both methods attempted the same four papers.
'''),
code('''test_rows, test_summary = a.evaluate(split='test')
display(pd.DataFrame(test_rows)[['paper_id','method','tp','fp','fn','precision','recall','f1','schema_valid','seconds']])
display(pd.DataFrame(test_summary))
assert all(s['completed_cohort'] for s in test_summary), 'Finish the matched cohort before claiming a comparison.'
assert len(test_summary) == 2, 'Both methods must be present.' ''') ,
md('''## 12. Review automatic matching and semantic support

Open `results/matching_audit_test.csv`. Check false positives and false negatives
for equivalent wording. To accept a semantically correct existing prediction as
an existing reference match, add a row to `manual_matches_test.csv` with the
paper, method, `in_scope_prediction_index`, `gold_id` and a review note. The next
evaluation uses one-to-one matching with those accepted pairs. Preserve that
review file. Do not change the frozen test reference facts after seeing outputs.
If a valid fact was absent from the references, disclose the pilot as exploratory
and fix the annotation protocol before a fresh held-out experiment.

Use the widget below to review ALL generated claims for source support. The
claim-review CSV is editable too. A quote occurring on a page does not prove the
claim is correct. Mark `supported`, `unsupported` or `ambiguous` after checking
the source. Review rates are reported so a partial review stays visible.
'''),
code('''review_path = root / 'results/claim_review_test.csv'
review = pd.read_csv(review_path, keep_default_na=False)
claim_index = widgets.IntSlider(value=0, min=0, max=max(0,len(review)-1), description='Claim')
support_choice = widgets.Dropdown(options=['','supported','unsupported','ambiguous'], description='Support')
error_choice = widgets.Dropdown(options=['','wrong_value','wrong_role','missing_condition','wrong_evidence','comparison_contamination','other'], description='Error')
review_note = widgets.Textarea(description='Note')
review_display = widgets.Output()
save_button = widgets.Button(description='Save review')
def show_claim(change=None):
    i = claim_index.value
    row = review.iloc[i]
    support_choice.value = row.semantic_support
    error_choice.value = row.error_category
    review_note.value = row.notes
    with review_display:
        clear_output(wait=True)
        print(row.paper_id, row.method, 'fact', row.fact_index)
        claim = json.loads(row.claim)
        print(json.dumps(claim, indent=2, ensure_ascii=False))
        evidence = claim.get('evidence', [])
        if evidence:
            paper = next(p for p in a.papers() if p['paper_id'] == row.paper_id)
            with fitz.open(root / paper['pdf']) as pdf:
                pno = int(evidence[0]['page']) - 1
                if 0 <= pno < len(pdf):
                    display(Image(data=pdf[pno].get_pixmap(dpi=100).tobytes('png')))
def save_claim(button):
    i = claim_index.value
    review.loc[i,['semantic_support','error_category','notes']] = [support_choice.value,error_choice.value,review_note.value]
    review.to_csv(review_path,index=False)
    print('Saved claim',i)
save_button.on_click(save_claim)
claim_index.observe(show_claim,names='value')
display(claim_index, review_display, widgets.HBox([support_choice,error_choice]), review_note, save_button)
if len(review): show_claim()'''),
md('''## 13. Save the reviewed scores and figures

If semantic review is incomplete, report its coverage and the reviewed subset's
unsupported rate. Do not describe the quote-anchor rate as a hallucination rate.
'''),
code('''test_rows, test_summary = a.evaluate(split='test')
display(pd.DataFrame(test_summary))
display(pd.DataFrame(a.summarize_manual_review(split='test')))
figure_dir = a.make_figures(split='test')
display(Image(filename=str(figure_dir / 'per_paper_f1_test.png')))
display(Image(filename=str(figure_dir / 'pooled_metrics_test.png')))'''),
md('''## 14. Package what you will show tomorrow

The discussion ZIP includes metrics, plots, validation, design briefs, logs and
the frozen protocol. It excludes model weights and the environment. Keep your
model cache in this project folder for the next session. Read `TOMORROW.md` for
the short presentation order and speaking notes.
'''),
code('''import zipfile
export = root / 'PartA_Discussion_Results.zip'
include = [root/'protocol_frozen.json', root/'task_schema.json', root/'data/manifest.json']
include += [p for p in (root/'results').rglob('*') if p.is_file()]
with zipfile.ZipFile(export,'w',zipfile.ZIP_DEFLATED) as z:
    for path in include:
        if path.exists(): z.write(path, path.relative_to(root))
print('Download this file from JupyterLab:', export.name)
print('Show the actual completed-paper count, scores, source-linked example, and failure cases.')'''),
], kernel='rocktnet-parta', display='RoCktNet Part A (Python)')

print('Saved and validated 00_Setup.ipynb and 01_PartA_Experiments.ipynb')
