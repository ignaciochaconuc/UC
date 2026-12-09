from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
for n in 'ACBO':
    for stage in ['piloto','extension','extension01','extension05','extension10','extension15']:
        folder=ROOT/f'casos/{n}/logs_{stage}'
        if not folder.exists():continue
        if (folder/'resultado.json').exists():
            if '--running' not in sys.argv:print(n,stage,json.loads((folder/'resultado.json').read_text()))
            continue
        events=[json.loads(v) for v in (folder/'monitor.jsonl').read_text().splitlines() if v.strip()]
        resources=[v for v in events if v['event']=='resources']
        steps=[v for v in events if v['event']=='step']
        if steps:
            s=steps[-1];r=resources[-1] if resources else {}
            force=sorted((ROOT/f'casos/{n}/postProcessing/arrastre').glob('*/forceCoeffs.dat'),key=lambda p:float(p.parent.name))
            lines=[v for v in force[-1].read_text().splitlines() if v and not v.startswith('#')] if force else []
            print(n,stage,dict(time_s=s['time'],wall_s=round(s['wall_s'],1),co=s['co'],continuity=s['continuity'],RSS_MiB=r.get('RSS_MiB'),force_last_line=lines[-1] if lines else None))
