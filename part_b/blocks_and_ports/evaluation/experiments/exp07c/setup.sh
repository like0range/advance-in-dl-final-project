#!/bin/bash
set -euo pipefail
: "${DL_PYTHON:?source setup_env.sh first}"
export PYTHONNOUSERSITE=1
unset PYTHONPATH
rt="$PWD/runs/exp07c-runtime"
mkdir -p "$rt"/{deps,ocr/model} runs/logs
cd "$rt"
checkout(){
    local dir=$1 url=$2 rev=$3
    if [[ ! -d "$dir/.git" ]]; then
        git init "$dir"
        git -C "$dir" remote add origin "$url"
    fi
    if ! git -C "$dir" rev-parse --verify HEAD >/dev/null 2>&1; then
        if [[ $dir == repo ]]; then git -C "$dir" sparse-checkout set code/info-extraction-pipeline; fi
        git -C "$dir" fetch --depth=1 --filter=blob:none origin "$rev"
        git -C "$dir" checkout --detach FETCH_HEAD
    fi
    test "$(git -C "$dir" rev-parse HEAD)" = "$rev"
    git -C "$dir" diff --quiet HEAD
}
checkout repo https://github.com/xz-group/RoCktNet.git 5877735c2778895e84acad3bb91855aa985322ae
checkout hawp https://github.com/cherubicXN/hawp.git 92ae446875ef9296fc95de7313519aabd638ebb5
hash=b722673e5f8de6b8a5fc44b560a96f97cafa367f8958f436d2e93c74f0619dc1
if [[ ! -s hawp.pth ]]; then
    curl -fL --retry 3 https://github.com/cherubicXN/hawp-torchhub/releases/download/HAWPv3/hawpv3-imagenet-03a84.pth -o hawp.part
    echo "$hash  hawp.part" | sha256sum -c -
    mv hawp.part hawp.pth
fi
echo "$hash  hawp.pth" | sha256sum -c -
"$DL_PYTHON" -m venv --system-site-packages venv
py="$rt/venv/bin/python"
"$py" -c 'from importlib.metadata import version
for n in ("torch","torchvision","numpy","scipy","Pillow"): print(n+"=="+version(n))' > constraints.txt
"$py" -m pip install --only-binary=:all: -c constraints.txt ninja yacs scikit-image shapely matplotlib h5py python-json-logger seaborn kornia easydict python-bidi pyclipper easyocr==1.7.2
"$py" -m pip freeze > packages.txt
ocr(){
    local f=$1 tag=$2 digest=$3
    if [[ ! -s ocr/model/$f.pth ]]; then
        curl -fL --retry 3 "https://github.com/JaidedAI/EasyOCR/releases/download/$tag/$f.zip" -o "$f.zip"
        unzip -p "$f.zip" "$f.pth" > "$f.part"
        echo "$digest  $f.part" | md5sum -c -
        mv "$f.part" "ocr/model/$f.pth"
    fi
    echo "$digest  ocr/model/$f.pth" | md5sum -c -
}
ocr craft_mlt_25k pre-v1.1.6 2f8227d2def4037cdb3b34389dcf9ec1
ocr english_g2 v1.3 5864788e1821be9e454ec108d61b887d
echo 'Runtime staged. Submit the CPU job.'
