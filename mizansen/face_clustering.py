"""Automatic unsupervised face clustering ('Kişi 1', 'Kişi 2', ...) with one-shot rename."""
import numpy as np

from .location import safe_folder_name
from .scanner import PHOTO_EXT
from pathlib import Path

UNKNOWN_PERSON = 'Diğer Kişiler'


def _cosine(a, b):
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if not na or not nb:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def cluster_faces(paths, extractor, threshold=0.40):
    """Cluster faces extracted from photo paths without pre-registered profiles.

    extractor: callable(path) -> list[dict] where each dict contains 'vector' (iterable of floats).
    Returns (assignments, cluster_info):
      assignments: dict[str(path) -> label] (e.g. 'Kişi 1' or 'Diğer Kişiler')
      cluster_info: list[dict] sorted by size desc: {'label', 'count', 'samples'}
    """
    clusters = []  # each: {'vectors': [], 'centroid': np.ndarray, 'files': set(), 'samples': []}
    assignments = {}

    for raw in paths:
        p = Path(raw)
        key = str(p)
        if p.suffix.lower() not in PHOTO_EXT:
            assignments[key] = UNKNOWN_PERSON
            continue
        try:
            detected = extractor(p) or []
        except Exception:
            detected = []
        if not detected:
            assignments[key] = UNKNOWN_PERSON
            continue

        # Assign the photo to the cluster of its most confident/matching primary face
        best_cluster_idx = None
        best_score = threshold
        best_vec = np.asarray(detected[0]['vector'], dtype=np.float32)

        for entry in detected:
            vec = np.asarray(entry['vector'], dtype=np.float32)
            for idx, cluster in enumerate(clusters):
                score = _cosine(vec, cluster['centroid'])
                if score > best_score:
                    best_score = score
                    best_cluster_idx = idx
                    best_vec = vec

        if best_cluster_idx is None:
            clusters.append({
                'vectors': [best_vec],
                'centroid': best_vec,
                'files': [key],
                'samples': [key],
            })
            assignments[key] = f'__cluster_{len(clusters) - 1}'
        else:
            cl = clusters[best_cluster_idx]
            cl['vectors'].append(best_vec)
            cl['centroid'] = np.mean(cl['vectors'], axis=0)
            if key not in cl['files']:
                cl['files'].append(key)
            if len(cl['samples']) < 3 and key not in cl['samples']:
                cl['samples'].append(key)
            assignments[key] = f'__cluster_{best_cluster_idx}'

    # Rename clusters by size descending -> 'Kişi 1', 'Kişi 2', ...
    indexed = sorted(enumerate(clusters), key=lambda pair: len(pair[1]['files']), reverse=True)
    id_to_label = {}
    cluster_info = []
    for rank, (old_idx, cl) in enumerate(indexed, 1):
        label = f'Kişi {rank}'
        id_to_label[f'__cluster_{old_idx}'] = label
        cluster_info.append({
            'label': label,
            'count': len(cl['files']),
            'samples': list(cl['samples']),
        })

    for key, val in list(assignments.items()):
        if val in id_to_label:
            assignments[key] = id_to_label[val]
    return assignments, cluster_info


def rename_cluster_in_plan(plan, old_label, new_name):
    """Rename a cluster folder label inside a built auto-sort plan."""
    clean = safe_folder_name(new_name, old_label)
    if not clean or clean == old_label:
        return 0
    dest = Path(plan['dest_root'])
    changed = 0
    for item in plan['items']:
        if item.get('person') == old_label:
            item['person'] = clean
            parts = [clean, item['year'], item['month']]
            filename = Path(item['target']).name
            target = dest.joinpath(*parts, filename)
            item['relative'] = '/'.join(parts + [filename])
            item['target'] = str(target)
            item['already'] = str(Path(item['source'])).casefold() == str(target).casefold()
            changed += 1
    if 'people' in plan.get('summary', {}) and old_label in plan['summary']['people']:
        cnt = plan['summary']['people'].pop(old_label)
        plan['summary']['people'][clean] = plan['summary']['people'].get(clean, 0) + cnt
    for info in plan.get('clusters', []):
        if info['label'] == old_label:
            info['label'] = clean
    return changed


def default_face_extractor():
    """Return a FaceModel.extract callable if local YuNet/SFace models are present."""
    try:
        from . import faces
        if not (faces.MODELS / 'face_detection_yunet_2023mar.onnx').is_file():
            return None
        if not (faces.MODELS / 'face_recognition_sface_2021dec.onnx').is_file():
            return None
        model = faces.FaceModel()
        return model.extract
    except Exception:
        return None
