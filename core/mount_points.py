"""Sistema de pontos de ancoragem (MountPoints / Sockets) para composição de cenas 3D."""

from dataclasses import dataclass
import numpy as np
import trimesh


@dataclass(frozen=True)
class MountPoint:
    """Define um ponto de encaixe mecânico em coordenadas locais (cm)."""

    nome: str
    categoria: str
    posicao: tuple[float, float, float]
    rotacao_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)
    vetor_explosao: tuple[float, float, float] = (0.0, 0.0, 0.0)
    limites_cm: tuple[float, float, float] | None = None

    def matriz_transformacao(
        self, fator_explosao: float = 0.0, matriz_base: np.ndarray | None = None
    ) -> np.ndarray:
        """
        Retorna a matriz homogênea 4x4 do ponto de encaixe (rotação XYZ intrínseca
        seguida de translação + deslocamento opcional de vista explodida).
        """
        rx, ry, rz = np.radians(self.rotacao_deg)
        mat_rot = trimesh.transformations.euler_matrix(rx, ry, rz, axes="sxyz")

        fator = float(np.clip(fator_explosao, 0.0, 2.0))
        tx = self.posicao[0] + self.vetor_explosao[0] * fator
        ty = self.posicao[1] + self.vetor_explosao[1] * fator
        tz = self.posicao[2] + self.vetor_explosao[2] * fator
        mat_trans = trimesh.transformations.translation_matrix((tx, ty, tz))

        local = mat_trans @ mat_rot
        if matriz_base is not None:
            return matriz_base @ local
        return local


def acoplar_cena(
    cena_destino: trimesh.Scene,
    cena_peca: trimesh.Scene,
    prefixo_no: str,
    matriz_transformacao: np.ndarray,
) -> list[str]:
    """
    Insere todas as geometrias de `cena_peca` dentro de `cena_destino` preservando
    hierarquia semântica de nomes (`prefixo_no/nome_no`) e materiais PBR.
    """
    nos_adicionados: list[str] = []
    for nome_no in cena_peca.graph.nodes_geometry:
        mat_local, nome_geom = cena_peca.graph[nome_no]
        geom = cena_peca.geometry.get(nome_geom)
        if not isinstance(geom, trimesh.Trimesh):
            continue

        copia = geom.copy()
        mat_final = matriz_transformacao @ mat_local
        copia.apply_transform(mat_final)

        no_destino = f"{prefixo_no}/{nome_no}"
        cena_destino.add_geometry(
            copia, node_name=no_destino, geom_name=no_destino
        )
        nos_adicionados.append(no_destino)
    return nos_adicionados
