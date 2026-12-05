"""Offline reproducible audit and registered experiments."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ.setdefault(name,'1')
import argparse
from lab.research import run
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['audit','baselines','elastic','lambdamart','allocation','exposure','verify','report','lseg','lseg-price','lseg-report'])
    parser.add_argument('--source',type=str,help='LSEG workbook directory (required for lseg)')
    parser.add_argument('--audit-path',type=str,help='Previously executed matching LSEG audit directory')
    parser.add_argument('--run',type=str,help='Executed price-study directory to verify and report')
    args=parser.parse_args()
    if args.stage=='lseg-report':
        if not args.run:parser.error('lseg-report requires --run')
        from lab.lseg_reporting import verify_and_report
        verify_and_report(args.run)
    elif args.stage in ('lseg','lseg-price'):
        if not args.source:parser.error('lseg requires --source')
        from lab.lseg import run_pipeline,run_price_study
        if args.stage=='lseg-price':run_price_study(args.source,args.audit_path)
        else:run_pipeline(args.source)
    else:run(args.stage)
