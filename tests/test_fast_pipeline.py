import sys,time,json
from pathlib import Path
from unittest.mock import patch
from test_content_groups import ContentTests,e
case=ContentTests();case.setUp()
try:
    for index in range(12):
        case.photo(name=f'IMG_20240615_{index:06d}.jpg')
    before=time.perf_counter()
    with patch.object(e,'ensure_detailed_model',side_effect=AssertionError('Heavy model started')):
        result=e.analyze(1)
    total=time.perf_counter()-before
    assert result['analyzed']==12,result
    assert result['model']=='clip-fast-v1'
    # Cached results remain valid across backend selection changes.
    with patch.object(e,'classify',side_effect=AssertionError('Cached image reclassified')):
        cached=e.analyze(1,model='another-backend')
    assert cached['cached']==12,cached
    assert all(Path(row['payload']['source']).exists() for row in e.all_items())
    report={'files':12,'elapsed_seconds':round(total,3),'seconds_per_file_including_startup':round(total/12,3),'model':result['model'],'cached':cached['cached'],'originals_preserved':True}
    Path('fast_pipeline_benchmark.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)
finally:
    case.tearDown()
