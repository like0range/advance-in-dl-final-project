#!/bin/bash
#SBATCH --job-name=parta-prep-v2
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --account=eece7398.202710
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=v.verma@northeastern.edu
#SBATCH --output=logs/%x-%j.out
module load cuda/12.1.1
source "$HOME/Final_Project_DL/RoCktNet_PartA_Starter/slurm/common.sh"
# Docling evidence v2 (sections, labels, figure/table numbers) for the corpus in data/manifest.json.
# No model inference and no gold labels are used. Writes data/prepared_v2/ only.
python -m parta.prepare_v2 --manifest data/manifest.json
python - <<'PY'
import json, glob, collections
for f in sorted(glob.glob('data/prepared_v2/*/structured.json')):
    p = json.load(open(f)); s = p['sources']
    print(p['paper_id'], len(s), 'sources;', len(p['section_headings']), 'headings;',
          sum(1 for x in s if x['section']), 'with section;', sum(1 for x in s if x['ref_label']), 'with fig/table no.;',
          dict(collections.Counter(x['label'] for x in s)))
PY
echo "DONE $(date -Is)"
