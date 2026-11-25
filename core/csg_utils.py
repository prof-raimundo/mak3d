"""Utilitários de operações booleanas CSG (Manifold3D) do mak3d Studio."""

from pathlib import Path
import trimesh


def furar_malha(malha_base, raio_furo, altura_furo, posicao_xyz):
    """Subtrai um cilindro da malha base usando o motor booleano Manifold3D."""
    cilindro_corte = trimesh.creation.cylinder(
        radius=raio_furo, height=altura_furo, sections=32
    )
    cilindro_corte.apply_translation(posicao_xyz)
    return malha_base.difference(cilindro_corte, engine="manifold")


def cortar_caixa(malha_base, dimensoes_corte, posicao_xyz):
    """Subtrai uma caixa da malha base usando o motor booleano Manifold3D."""
    caixa_corte = trimesh.creation.box(extents=dimensoes_corte)
    caixa_corte.apply_translation(posicao_xyz)
    return malha_base.difference(caixa_corte, engine="manifold")


def imagem_para_malha_3d(
    caminho_imagem: str | Path,
    largura_cm: float = 10.0,
    espessura_cm: float = 0.3,
    limiar: int = 128,
    remover_fundo: bool = False,
) -> trimesh.Trimesh:
    """Wrapper de compatibilidade delegando para `motor_imagem_v2.imagem_para_silhueta_solida`."""
    from motor_imagem_v2 import imagem_para_silhueta_solida

    return imagem_para_silhueta_solida(
        caminho_imagem,
        largura_cm=largura_cm,
        espessura_cm=espessura_cm,
        remover_fundo=remover_fundo,
        limiar=limiar,
    )
