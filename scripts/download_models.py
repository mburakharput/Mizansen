"""Download pinned public model files; never upload archive data."""
import hashlib
import json
import os
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[1]/'models'
from mizansen.model_assets import persistent_dir

def download(url,target,digest):
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest()==digest:
        print('Ready:',target.name);return
    temporary=target.with_suffix(target.suffix+'.download')
    checksum=hashlib.sha256()
    with requests.get(url,stream=True,timeout=(20,120)) as reply:
        reply.raise_for_status()
        with temporary.open('wb') as handle:
            for chunk in reply.iter_content(1024*1024):
                if chunk: checksum.update(chunk);handle.write(chunk)
    if checksum.hexdigest()!=digest:
        temporary.unlink(missing_ok=True)
        raise RuntimeError('Checksum mismatch: '+target.name)
    os.replace(temporary,target)
    print('Installed:',target.name)

def main():
    clip=persistent_dir();clip.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/'clip-fast'/'manifest.json').read_text(encoding='utf-8'))
    for name,digest in manifest['files'].items():
        folder='onnx/' if name.endswith('.onnx') else ''
        download(f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{folder}{name}",clip/name,digest)
    faces=ROOT/'faces';manifest=json.loads((faces/'manifest.json').read_text(encoding='utf-8'))
    for name,digest in manifest['files'].items():
        folder='face_detection_yunet' if 'detection' in name else 'face_recognition_sface'
        download(f"https://media.githubusercontent.com/media/opencv/opencv_zoo/{manifest['revision']}/models/{folder}/{name}",faces/name,digest)

if __name__=='__main__': main()
