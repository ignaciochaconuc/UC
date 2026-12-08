"""Auditoría estática y manifiesto de cierre. No ejecuta OpenFOAM."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / 'caso_O_extension'


def save(path, obj):
    (ROOT / path).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


checks = {}
for name, base in [('originales', None), ('copia', CASE)]:
    rows = json.loads((ROOT / f'auditoria/{name}_sha256.json').read_text())
    bad = []
    for filename, expected in rows.items():
        path = Path(filename) if base is None else base / filename
        if not path.is_file() or sha(path) != expected:
            bad.append(filename)
    checks[name] = {'files_checked': len(rows), 'changed_or_missing': bad}
    assert not bad, (name, bad)

result = json.loads((CASE / 'logs_extension/resultado.json').read_text())
summary = json.loads((ROOT / 'resultados/series_resumen.json').read_text())
fields = json.loads((ROOT / 'resultados/campos_y_estela.json').read_text())
assert result['complete'] and result['returncode'] == 0
assert result['physical_end_s'] == .1 and result['wall_s'] < 1200
assert result['peak_RSS_MiB'] < 4096 and not summary['runtime']['alarms']
assert fields['all_fields_finite']

checkpoints = []
required = ['U', 'p', 'k', 'omega', 'nut', 'phi',
            'U_0', 'k_0', 'omega_0', 'phi_0']
for base in [CASE] + [CASE / f'processor{i}' for i in range(4)]:
    times = sorted((x for x in base.iterdir()
                    if x.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?', x.name)
                    and float(x.name) >= .002), key=lambda x: float(x.name))
    for time in times:
        assert all((time / field).is_file() for field in required), str(time)
        if base != CASE:
            assert (time / 'uniform/time').is_file(), str(time)
    assert len(times) == 21 and float(times[-1].name) == .1
    checkpoints.append({'base': str(base.relative_to(ROOT)),
                        'times': [float(t.name) for t in times]})

for script in (ROOT / 'scripts').glob('*.py'):
    ast.parse(script.read_text(), filename=str(script))
processes = subprocess.run(
    ['pgrep', '-a', '-x',
     'foamRun|snappyHexMesh|blockMesh|reconstructPar|foamPostProcess|foamToVTK'],
    capture_output=True, text=True)
assert processes.returncode == 1, processes.stdout

assessment = {
    'exploratory_window_s': [.08, .1],
    'exploratory_Cd_mean': .3519925828444182,
    'temporal_standard_deviation_including_drift': .000582198172489,
    'between_half_means_change_percent': -.286855160684,
    'incipient_stabilization_of_mean': True,
    'statistical_stationarity_proven': False,
    'temporal_discretization_convergence_proven': False,
    'definitive_Cd_mean': None,
    'proposed_future_end_s': .15,
    'proposed_future_candidate_window_s': [.1, .15],
    'future_execution_requires_authorization': True,
    'other_designs_executed': False,
    'note': 'Ventana descriptiva corta; σ no es incertidumbre del promedio. '
            'La planificación futura debe comprobar cada diseño por separado.'
}
save('resultados/interpretacion.json', assessment)
state = {
    'status': 'FINALIZADO_ANALIZADO_EXPLORATORIO',
    'start_s': .05, 'physical_end_s': .1,
    'mpi_ranks': 4, 'solver_wall_s': result['wall_s'],
    'peak_aggregate_RSS_MiB_sampled': result['peak_RSS_MiB'],
    'new_steps': summary['runtime']['steps'],
    'guard_alarms': [], 'solver_returncode': 0,
    'originals_intact': True, 'other_designs_executed': False,
    'cluster_used': False, 'mesh_modified': False,
    'statistical_convergence_claim': False,
    'report': 'INFORME_O_010.md',
    'stop_after_this_run': True
}
save('resultados/ESTADO_FINAL.json', state)
save('caso_O_extension/ESTADO.json', state)
checks.update({
    'solver': result, 'checkpoints': checkpoints,
    'all_saved_fields_finite': fields['all_fields_finite'],
    'max_native_vs_OpenFOAM_Co_difference': max(
        r['postCo_native_max_abs_difference'] for r in fields['rows']),
    'syntax_and_report_links': 'OK', 'OpenFOAM_processes_remaining': [],
    'scope': 'O únicamente; no solver adicional, no mallado, no clúster',
})
save('auditoria/verificacion_final.json', checks)
for doc in ROOT.glob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)', doc.read_text()):
        if not target.startswith(('http:', 'https:')):
            assert (doc.parent / target).exists(), (str(doc), target)

manifest = ROOT / 'auditoria/manifest.sha256'
lines = []
for path in sorted(ROOT.rglob('*')):
    if path.is_file() and path != manifest and '__pycache__' not in path.parts:
        lines.append(f'{sha(path)}  {path.relative_to(ROOT)}\n')
manifest.write_text(''.join(lines))
print(json.dumps({'original_files_verified': checks['originales']['files_checked'],
                  'copied_files_unchanged': checks['copia']['files_checked'],
                  'manifest_files': len(lines), 'status': state['status']}, indent=2))
