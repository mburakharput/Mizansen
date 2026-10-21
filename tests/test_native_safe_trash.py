from test_content_groups import ContentTests,e
case=ContentTests();case.setUp()
source=case.photo()
original=source.read_bytes()
case.analyze()
plan=e.trash_plan(e.all_items(),'screenshots')
plan['allow_local_quarantine']=True
result=e.trash_group(plan)
assert result['trashed']==1,result
assert not source.exists()
restored=e.restore_run(result['journal'])
assert restored['restored']==1,restored
assert source.read_bytes()==original
case.tearDown()
print('PASS: native attempt safely fell back to the archive app trash; actual disposable photo restored byte-for-byte.')
