#!/usr/bin/env python3
"""Reproducible read-only report dependency comparison; no hash replacement."""
import argparse
import json
from pathlib import Path
from collections import Counter
from migration_store import digest
from flow_readers.revalidation import dependency_ids,semantic_hash

def main():
 p=argparse.ArgumentParser();p.add_argument('report',type=Path);p.add_argument('comparison',type=Path);p.add_argument('selected',type=Path);args=p.parse_args()
 values=[json.loads(path.read_bytes()) for path in (args.report,args.comparison,args.selected)];report,old,new=values
 ids=dependency_ids(report);before={r['id']:r for r in old['elements']};after={r['id']:r for r in new['elements']}
 changed=[rid for rid in sorted(ids) if rid not in before or rid not in after or before[rid]!=after[rid]]
 changed_all=[rid for rid in before.keys()&after.keys() if before[rid]!=after[rid]]
 checks={'analysis_identity':old['analysis_id']==new['analysis_id']==report['scope']['analysis_id'],
  'reference_date':old['scope']['reference_date']==new['scope']['reference_date']==report['scope']['reference_date'],
  'scope':old['scope']==new['scope'],'complete_source_register':old['sources']==new['sources'],'all_report_dependencies':not changed}
 result={'status':'passed' if all(checks.values()) else 'blocked','checks':checks,'report_sha256':digest(args.report.read_bytes()),
  'report_expected_analysis_sha256':report['scope']['analysis_sha256'],'comparison_sha256':digest(args.comparison.read_bytes()),'selected_sha256':digest(args.selected.read_bytes()),
  'full_analysis_equivalence_claimed':False,'dependency_count':len(ids),'source_count':len(new['sources']),'changed_dependencies':changed,
  'comparison_changes':{'added_elements':len(after.keys()-before.keys()),'removed_elements':len(before.keys()-after.keys()),'changed_element_kinds':dict(Counter(after[r]['kind'] for r in changed_all))},
  'dependencies':{'scope_sha256':semantic_hash(new['scope']),'sources_sha256':semantic_hash(new['sources']),'elements':{rid:semantic_hash(after[rid]) for rid in sorted(ids) if rid in after}}}
 print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if all(checks.values()) else 1
if __name__=='__main__':raise SystemExit(main())
