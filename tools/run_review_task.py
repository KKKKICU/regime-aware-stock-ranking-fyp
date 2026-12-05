"""Small local command receipt runner. No agent orchestration, APIs or retries.

The task commands are trusted local code, not a sandbox. Successful commands are
necessary evidence; a separate reviewer still assesses scientific claims.
"""
from __future__ import annotations
import argparse, fnmatch, hashlib, json, os, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ('id','objective','scope_classification','acceptance_criteria',
    'expected_changed_files','required_deterministic_checks','expected_output_artifacts',
    'prohibited_changes','completion_definition','max_automatic_fix_review_cycles')

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def validate_contract(task):
    for key in REQUIRED:
        if key not in task or task[key] in ('',None,[]):raise ValueError('Missing contract field: '+key)
    if task['max_automatic_fix_review_cycles'] not in (1,2):raise ValueError('Fix-cycle cap must be1 or2')
    if task['max_automatic_fix_review_cycles']==2 and not task.get('second_cycle_justification'):
        raise ValueError('A second cycle requires recorded justification')
    for key in ('expected_changed_files','expected_output_artifacts'):
        if any(Path(p).is_absolute() or '..' in Path(p).parts for p in task[key]):raise ValueError('Paths must stay relative to their declared root')
    ids=[]
    for c in task['required_deterministic_checks']:
        if not isinstance(c.get('argv'),list) or not c['argv'] or not all(isinstance(s,str) for s in c['argv']):raise ValueError('argv must be nonempty strings')
        if not c.get('id') or not all(s.isalnum() or s in '-_' for s in c['id']):raise ValueError('Unsafe/missing check ID')
        ids.append(c['id'])
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate check IDs')

def verify_receipt(folder):
    folder=Path(folder).resolve();r=json.loads((folder/'receipt.json').read_text())
    if r['deterministic_status']!='PASS' or not r['commands'] or any(c['exit_code']!=0 for c in r['commands']):raise ValueError('Failed or empty command evidence')
    contract=ROOT/r['contract']
    if sha(contract)!=r['contract_sha256']:raise ValueError('Changed task contract')
    task=json.loads(contract.read_text());validate_contract(task)
    if r['task_id']!=task['id']:raise ValueError('Task identity mismatch')
    if r.get('output_directory')!=str(folder) or not r.get('python_executable'):raise ValueError('Missing/mismatched execution context')
    checks=task['required_deterministic_checks']
    if [c['id'] for c in r['commands']]!=[c['id'] for c in checks]:raise ValueError('Missing/duplicate/unexpected command evidence')
    required={'changes.patch'} | (set(task['expected_output_artifacts'])-{'receipt.json'})
    for n,(actual,expected) in enumerate(zip(r['commands'],checks),1):
        argv=[s.replace('{python}',r['python_executable']).replace('{output}',str(folder)) for s in expected['argv']]
        log=f'{n:02d}-{expected["id"]}.log';required.add(log)
        if actual['argv']!=argv or actual['cwd']!=str(ROOT) or actual['log']!=log:raise ValueError('Command invocation/log differs from contract')
    if r['expected_output_artifacts']!=task['expected_output_artifacts']:raise ValueError('Output requirements differ from contract')
    if not required<=set(r['evidence_sha256']):raise ValueError('Required evidence lacks hashes')
    for path,h in r['evidence_sha256'].items():
        if Path(path).is_absolute() or '..' in Path(path).parts:raise ValueError('Evidence path escapes output directory')
        if sha(folder/path)!=h:raise ValueError('Changed evidence: '+path)
    for path,h in r['reviewed_files_sha256'].items():
        if sha(ROOT/path)!=h:raise ValueError('Changed reviewed file: '+path)
    for path in r['expected_output_artifacts']:
        if not (folder/path).is_file():raise ValueError('Missing required artifact: '+path)
    return r

def run(contract,output):
    contract=Path(contract).resolve();task=json.loads(contract.read_text());validate_contract(task)
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
    before=git('status','--porcelain=v1').decode()
    changed=git('diff','HEAD','--name-only','-z').decode().split('\0')
    if any(p and not any(fnmatch.fnmatch(p,pattern) for pattern in task['expected_changed_files']) for p in changed):raise ValueError('Tracked change outside contract')
    paths=sorted(set(p for pattern in task['expected_changed_files'] for p in ROOT.glob(pattern) if p.is_file()))
    # New implementation files must be staged so the actual patch includes them.
    newcode=[p for p in paths if p.suffix=='.py' and not git('ls-files','--',str(p.relative_to(ROOT))).strip()]
    if newcode:raise ValueError('Stage new Python files before receipt capture; otherwise git diff omits them')
    hashes={str(p.relative_to(ROOT)):sha(p) for p in paths if output not in p.parents}
    receipt=dict(task_id=task['id'],contract=str(contract.relative_to(ROOT.resolve())),contract_sha256=sha(contract),
        python_executable=sys.executable,output_directory=str(output),
        baseline_commit=git('rev-parse','HEAD').decode().strip(),started_utc=datetime.now(timezone.utc).isoformat(),
        initial_status=before,reviewed_files_sha256=hashes,commands=[],
        expected_output_artifacts=task['expected_output_artifacts'],deterministic_status='FAIL',
        scientific_readiness=task.get('scientific_readiness_expected','NOT_ASSESSED'),
        independent_review='REQUIRED_SEPARATELY;not performed by this runner',
        isolation='Trusted local commands;not an OS sandbox')
    (output/'changes.patch').write_bytes(git('diff','HEAD','--binary'))
    env=dict(os.environ,OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
    try:
        for n,c in enumerate(task['required_deterministic_checks'],1):
            argv=[s.replace('{python}',sys.executable).replace('{output}',str(output)) for s in c['argv']]
            log=f'{n:02d}-{c["id"]}.log';start=datetime.now(timezone.utc).isoformat()
            with (output/log).open('w') as f:
                result=subprocess.run(argv,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,check=False)
            receipt['commands'].append(dict(id=c['id'],argv=argv,cwd=str(ROOT),started_utc=start,exit_code=result.returncode,log=log))
            if result.returncode:raise ValueError('Check failed: '+c['id'])
        for f in task['expected_output_artifacts']:
            if f!='receipt.json' and not (output/f).is_file():raise ValueError('Missing expected artifact: '+f)
        if any(sha(ROOT/f)!=h for f,h in hashes.items()):raise ValueError('Reviewed files changed during checks')
        receipt['deterministic_status']='PASS'
    except Exception as e:
        receipt['failure']=str(e)
    finally:
        receipt['finished_utc']=datetime.now(timezone.utc).isoformat()
        receipt['evidence_sha256']={str(p.relative_to(output)):sha(p) for p in sorted(output.rglob('*')) if p.is_file() and p.name!='receipt.json'}
        (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['deterministic_status'],'receipt':str(output/'receipt.json'),'scientific_readiness':receipt['scientific_readiness']}))
    return 0 if receipt['deterministic_status']=='PASS' else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('contract');parser.add_argument('output',nargs='?');parser.add_argument('--verify',action='store_true');a=parser.parse_args()
    if a.verify:verify_receipt(a.contract);print('Receipt hashes and command statuses verified')
    else:
        if not a.output:parser.error('output required')
        sys.exit(run(a.contract,a.output))
