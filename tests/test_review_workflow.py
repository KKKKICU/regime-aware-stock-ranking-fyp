"""Workflow evidence tests use isolated temporary Git repos, never market models."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools import run_review_task as workflow

class ReviewWorkflowTests(unittest.TestCase):
    def contract(self,exit_code=0):
        return dict(id='fixture',objective='Check receipts',scope_classification='SOFTWARE_TEST',
            acceptance_criteria=['Record actual command evidence'],expected_changed_files=['task.json'],
            required_deterministic_checks=[dict(id='probe',argv=[sys.executable,'-c',f'print("executed fixture");raise SystemExit({exit_code})'])],
            expected_output_artifacts=['receipt.json','changes.patch','01-probe.log'],
            prohibited_changes=['Research data'],completion_definition='Commands and hashes verified',max_automatic_fix_review_cycles=1)

    def execute(self,root,task):
        subprocess.run(['git','init','-q',str(root)],check=True)
        subprocess.run(['git','-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-qm','fixture'],cwd=root,check=True)
        p=root/'task.json';p.write_text(json.dumps(task))
        with patch.object(workflow,'ROOT',root):status=workflow.run(p,root/'out')
        return status,root/'out'

    def test_missing_contract_item_is_rejected(self):
        q=self.contract();del q['acceptance_criteria']
        with self.assertRaises(ValueError):workflow.validate_contract(q)

    def test_second_cycle_requires_justification(self):
        q=self.contract();q['max_automatic_fix_review_cycles']=2
        with self.assertRaises(ValueError):workflow.validate_contract(q)
        q['second_cycle_justification']='Independent reviewer identified a reproducibility defect';workflow.validate_contract(q)

    def test_duplicate_or_unsafe_check_ids_are_rejected(self):
        q=self.contract();q['required_deterministic_checks']*=2
        with self.assertRaises(ValueError):workflow.validate_contract(q)
        q=self.contract();q['required_deterministic_checks'][0]['id']='../escape'
        with self.assertRaises(ValueError):workflow.validate_contract(q)

    def test_output_path_traversal_is_rejected(self):
        q=self.contract();q['expected_output_artifacts']=['../outside']
        with self.assertRaises(ValueError):workflow.validate_contract(q)

    def test_actual_nonzero_exit_is_retained_and_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);status,out=self.execute(root,self.contract(7))
            self.assertEqual(status,1)
            r=json.loads((out/'receipt.json').read_text());self.assertEqual(r['commands'][0]['exit_code'],7)
            self.assertIn('executed fixture',(out/'01-probe.log').read_text())
            with patch.object(workflow,'ROOT',root),self.assertRaises(ValueError):workflow.verify_receipt(out)

    def test_tampered_execution_log_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);status,out=self.execute(root,self.contract());self.assertEqual(status,0)
            with patch.object(workflow,'ROOT',root):workflow.verify_receipt(out)
            (out/'01-probe.log').write_text('replaced narrative')
            with patch.object(workflow,'ROOT',root),self.assertRaises(ValueError):workflow.verify_receipt(out)

    def test_changed_reviewed_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);_,out=self.execute(root,self.contract());(root/'task.json').write_text('{}')
            with patch.object(workflow,'ROOT',root),self.assertRaises(ValueError):workflow.verify_receipt(out)

    def test_missing_required_artifact_cannot_pass(self):
        with tempfile.TemporaryDirectory() as t:
            q=self.contract();q['expected_output_artifacts'].append('nonexistent.json')
            root=Path(t);status,out=self.execute(root,q);self.assertEqual(status,1)
            self.assertIn('Missing expected artifact',json.loads((out/'receipt.json').read_text())['failure'])

    def test_receipt_cannot_drop_required_commands(self):
        with tempfile.TemporaryDirectory() as t:
            q=self.contract();q['required_deterministic_checks'].append(dict(id='second',argv=[sys.executable,'-c','print("second executed")']))
            q['expected_output_artifacts'].append('02-second.log')
            root=Path(t);_,out=self.execute(root,q)
            receipt=json.loads((out/'receipt.json').read_text());receipt['commands']=receipt['commands'][:1]
            (out/'receipt.json').write_text(json.dumps(receipt))
            with patch.object(workflow,'ROOT',root),self.assertRaises(ValueError):workflow.verify_receipt(out)

    def test_receipt_requires_all_output_hashes(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);_,out=self.execute(root,self.contract())
            receipt=json.loads((out/'receipt.json').read_text());receipt['evidence_sha256'].pop('01-probe.log')
            (out/'receipt.json').write_text(json.dumps(receipt))
            with patch.object(workflow,'ROOT',root),self.assertRaises(ValueError):workflow.verify_receipt(out)

    def test_changed_command_argv_is_not_execution_evidence(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);_,out=self.execute(root,self.contract())
            receipt=json.loads((out/'receipt.json').read_text());receipt['commands'][0]['argv']=[sys.executable,'-c','print("different command")']
            (out/'receipt.json').write_text(json.dumps(receipt))
            with patch.object(workflow,'ROOT',root),self.assertRaises(ValueError):workflow.verify_receipt(out)

if __name__=='__main__':unittest.main()
