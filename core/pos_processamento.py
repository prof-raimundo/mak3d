"""Pipeline de pós-processamento automático para malhas 360° (IA e Volumétrico)."""

from dataclasses import dataclass
import importlib.util
import math

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

PRESETS_POLIGONOS: dict[str, int] = {
    "Low-Poly (~5k triângulos)": 5000,
    "Mid-Poly (~25k triângulos)": 25000,
    "High-Poly (~80k triângulos)": 80000,
    "Original (Sem decimação)": 0,
}


@dataclass
class RelatorioPosProcessamento:
    """Telemetria comparativa antes/depois do pós-processamento 360°."""

    faces_antes: int
    faces_depois: int
    watertight_antes: bool
    watertight_depois: bool
    escala_aplicada: float
    dimensoes_finais_cm: tuple[float, float, float]
    metodo_decimacao: str = "nenhum"
    remesh_aplicado: bool = False

    def formatar_markdown(self) -> str:
        wt_a = "Sim" if self.watertight_antes else "Não"
        wt_d = "Sim (Watertight)" if self.watertight_depois else "Não"
        dx, dy, dz = self.dimensoes_finais_cm
        return (
            f"**Pós-Processamento 360°:** "
            f"Triângulos: `{self.faces_antes:,} -> {self.faces_depois:,}` ({self.metodo_decimacao}) | "
            f"Watertight: `{wt_a} -> {wt_d}` | "
            f"Dimensões normalizadas: `{dx:.2f} × {dy:.2f} × {dz:.2f} cm`"
        )


def gerar_textura_dilatada(img_rgba: Image.Image) -> Image.Image:
    """
    Preenche pixels transparentes com a cor RGB do pixel opaco mais próximo via
    Transformada de Distância Euclidiana, eliminando halos escuros nas bordas UV.
    """
    arr = np.asarray(img_rgba.convert("RGBA"), dtype=np.uint8)
    rgb = arr[:, :, :3].copy()
    mascara_transp = arr[:, :, 3] < 128

    if np.any(mascara_transp) and not np.all(mascara_transp):
        _, indices = distance_transform_edt(mascara_transp, return_indices=True)
        rgb = rgb[indices[0], indices[1]]

    return Image.fromarray(rgb, mode="RGB")


def projetar_uv_planar(
    malha: trimesh.Trimesh,
    img_rgba: Image.Image,
    limites_xy: tuple[float, float, float, float] | None = None,
) -> trimesh.Trimesh:
    """
    Projeta coordenadas UV planares (XY) e aplica textura PBR dilatada (sem halos)
    sobre todos os vértices da malha 360°.
    """
    copia = malha.copy()
    verts = copia.vertices

    if limites_xy is not None:
        x_min, x_max, y_min, y_max = limites_xy
    else:
        x_min, x_max = float(verts[:, 0].min()), float(verts[:, 0].max())
        y_min, y_max = float(verts[:, 1].min()), float(verts[:, 1].max())

    span_x = max(x_max - x_min, 1e-6)
    span_y = max(y_max - y_min, 1e-6)
    u = np.clip((verts[:, 0] - x_min) / span_x, 0.0, 1.0)
    v = np.clip((verts[:, 1] - y_min) / span_y, 0.0, 1.0)
    uv = np.column_stack((u, v)).astype(np.float32)

    textura_rgb = gerar_textura_dilatada(img_rgba)
    copia.visual = TextureVisuals(
        uv=uv,
        material=PBRMaterial(
            baseColorTexture=textura_rgb,
            metallicFactor=0.18,
            roughnessFactor=0.45,
        ),
    )
    return copia


def auto_orientar_malha(
    malha: trimesh.Trimesh, eixo_vertical: str = "Y"
) -> trimesh.Trimesh:
    """
    Centraliza a malha horizontalmente na origem e apoia sua base exatamente em `0.0`
    no eixo vertical escolhido (`Y` padrão glTF ou `Z`).
    """
    eixo = eixo_vertical.strip().upper()
    if eixo not in ("Y", "Z"):
        raise ValueError("eixo_vertical deve ser 'Y' ou 'Z'.")

    copia = malha.copy()
    bounds = copia.bounds
    centro = (bounds[0] + bounds[1]) / 2.0

    if eixo == "Y":
        desloc = (-centro[0], -bounds[0][1], -centro[2])
    else:
        desloc = (-centro[0], -centro[1], -bounds[0][2])

    copia.apply_translation(desloc)
    return copia


def normalizar_escala_cm(
    malha: trimesh.Trimesh, dimensao_max_cm: float = 15.0
) -> tuple[trimesh.Trimesh, float]:
    """Escala a malha uniformemente para que sua maior dimensão seja `dimensao_max_cm`."""
    if dimensao_max_cm <= 0:
        raise ValueError("dimensao_max_cm deve ser positivo.")

    copia = malha.copy()
    maior = float(np.max(copia.extents))
    if maior <= 1e-6:
        return copia, 1.0

    fator = float(dimensao_max_cm) / maior
    copia.apply_scale(fator)
    return copia, fator


def reparar_watertight(
    malha: trimesh.Trimesh, resolucao_remesh: int = 64
) -> tuple[trimesh.Trimesh, bool]:
    """
    Limpa faces degeneradas/duplicadas, preenche buracos e corrige orientação de normais.
    Caso a malha continue aberta, aplica remeshing volumétrico via voxel + Marching Cubes
    para garantir um sólido *watertight* imprimível.
    """
    copia = malha.copy()
    copia.update_faces(copia.nondegenerate_faces())
    copia.update_faces(copia.unique_faces())
    copia.remove_unreferenced_vertices()

    if not copia.is_watertight:
        trimesh.repair.fill_holes(copia)
    trimesh.repair.fix_winding(copia)
    trimesh.repair.fix_normals(copia)

    if copia.is_watertight:
        return copia, False

    # Fallback robusto: remeshing volumétrico fechado via voxelização + marching_cubes
    maior = float(np.max(copia.extents))
    pitch = max(maior / float(max(24, resolucao_remesh)), 1e-4)
    grade = copia.voxelized(pitch=pitch).fill()
    fechada = grade.marching_cubes
    fechada.apply_transform(grade.transform)
    trimesh.repair.fix_winding(fechada)
    trimesh.repair.fix_normals(fechada)
    return fechada, True


def decimar_malha(
    malha: trimesh.Trimesh, alvo_triangulos: int
) -> tuple[trimesh.Trimesh, str]:
    """
    Reduz a contagem de triângulos para próximo de `alvo_triangulos`:
    - Usa `simplify_quadric_decimation` quando `fast_simplification` está disponível.
    - Caso contrário, utiliza remeshing volumétrico guiado por densidade alvo (preservando
      fechamento *watertight* sem dependências C++ externas).
    """
    if alvo_triangulos <= 0 or len(malha.faces) <= alvo_triangulos:
        return malha.copy(), "original"

    if importlib.util.find_spec("fast_simplification") is not None:
        simplificada = malha.simplify_quadric_decimation(face_count=int(alvo_triangulos))
        trimesh.repair.fix_normals(simplificada)
        return simplificada, "quadric"

    # Fallback puro Python/NumPy: escolhe resolução de grade proporcional a sqrt(alvo)
    resolucao = int(np.clip(round(math.sqrt(alvo_triangulos / 3.6)), 18, 128))
    maior = float(np.max(malha.extents))
    pitch = max(maior / float(resolucao), 1e-4)
    grade = malha.voxelized(pitch=pitch).fill()
    reduzida = grade.marching_cubes
    reduzida.apply_transform(grade.transform)
    trimesh.repair.fix_winding(reduzida)
    trimesh.repair.fix_normals(reduzida)
    return reduzida, f"remesh_voxel({resolucao}³)"


def pos_processar_malha_360(
    objeto: trimesh.Trimesh | trimesh.Scene,
    dimensao_max_cm: float = 15.0,
    alvo_triangulos: int = 0,
    garantir_watertight: bool = True,
    auto_orientar: bool = True,
    eixo_vertical: str = "Y",
    imagem_textura: Image.Image | None = None,
) -> tuple[trimesh.Trimesh, RelatorioPosProcessamento]:
    """Executa o pipeline completo de pós-processamento em uma malha 360° bruta."""
    if isinstance(objeto, trimesh.Scene):
        malha = objeto.to_geometry()
        if not isinstance(malha, trimesh.Trimesh):
            raise ValueError("A cena fornecida não possui malha triangular válida.")
    elif isinstance(objeto, trimesh.Trimesh):
        malha = objeto.copy()
    else:
        raise TypeError(f"Tipo não suportado: {type(objeto).__name__}")

    faces_antes = len(malha.faces)
    watertight_antes = bool(malha.is_watertight)
    remesh_aplicado = False
    metodo_dec = "original"

    if garantir_watertight:
        malha, remesh_aplicado = reparar_watertight(malha)

    if alvo_triangulos > 0 and len(malha.faces) > alvo_triangulos:
        malha, metodo_dec = decimar_malha(malha, alvo_triangulos)

    malha, escala = normalizar_escala_cm(malha, dimensao_max_cm=dimensao_max_cm)

    if auto_orientar:
        malha = auto_orientar_malha(malha, eixo_vertical=eixo_vertical)

    if imagem_textura is not None:
        malha = projetar_uv_planar(malha, imagem_textura)
    elif not hasattr(malha.visual, "material") or malha.visual.material is None:
        malha.visual.material = PBRMaterial(
            baseColorFactor=(0.72, 0.75, 0.78, 1.0),
            metallicFactor=0.2,
            roughnessFactor=0.45,
        )

    ext = malha.extents
    relatorio = RelatorioPosProcessamento(
        faces_antes=faces_antes,
        faces_depois=len(malha.faces),
        watertight_antes=watertight_antes,
        watertight_depois=bool(malha.is_watertight),
        escala_aplicada=escala,
        dimensoes_finais_cm=(float(ext[0]), float(ext[1]), float(ext[2])),
        metodo_decimacao=metodo_dec,
        remesh_aplicado=remesh_aplicado,
    )
    return malha, relatorio
