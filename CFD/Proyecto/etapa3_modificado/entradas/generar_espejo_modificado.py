"""Genera una primera variante paramétrica del espejo para CFD.

Entrada: STL original en milímetros (semiesfera orientada sobre +x).
Salida: STL en metros orientado para flujo +x, con punta aguas arriba.

El parámetro exponente=1 reproduce la curvatura axial original.
exponente>1 modifica la curvatura de la carcasa manteniendo el
perímetro de la cara plana, altura máxima y coordenadas transversales.
No implica una mejora aerodinámica comprobada.
"""
import argparse
from pathlib import Path
import numpy as np
import trimesh


def build(source: Path, destination: Path, exponent: float = 1.4):
    if exponent <= 0:
        raise ValueError('El exponente debe ser positivo')
    original = trimesh.load_mesh(source, process=True)
    if not original.is_watertight:
        raise RuntimeError('El STL original no es cerrado')
    vertices = np.array(original.vertices, dtype=float)
    height_mm = float(vertices[:, 0].max())
    if vertices[:, 0].min() < -1e-6:
        raise ValueError('Se espera el STL original con x >= 0 en milímetros')
    # Transformación en el eje del flujo; y,z y cara plana no cambian.
    axial = np.clip(vertices[:, 0] / height_mm, 0.0, 1.0)
    vertices[:, 0] = -height_mm * axial**exponent
    vertices *= 1e-3
    modified = trimesh.Trimesh(vertices=vertices, faces=original.faces.copy(), process=False)
    modified.invert()  # La reflexión en x invierte la orientación de las normales.
    if not modified.is_watertight or modified.volume <= 0:
        raise RuntimeError('Geometría inválida (cierre o normales)')
    destination.parent.mkdir(parents=True, exist_ok=True)
    modified.export(destination)
    return modified


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--original', default='espejo.stl')
    parser.add_argument('--salida', default='espejo_modificado.stl')
    parser.add_argument('--exponente', type=float, default=1.4)
    args = parser.parse_args()
    mesh = build(Path(args.original), Path(args.salida), args.exponente)
    print(f'STL: {args.salida}')
    print(f'Caras: {len(mesh.faces)}, cerrado: {mesh.is_watertight}')
    print(f'Cotas [m]: {mesh.bounds.tolist()}')
    print(f'Volumen [m3]: {mesh.volume:.9f}')
    print('Esta geometría es una hipótesis, no una mejora de Cd validada.')


if __name__ == '__main__':
    main()
