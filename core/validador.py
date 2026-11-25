from dataclasses import dataclass, field
from pathlib import Path
import trimesh


@dataclass
class ResultadoValidacao:
    """Resumo de integridade geométrica de uma malha, cena ou arquivo .glb."""

    num_geometrias: int
    total_vertices: int
    total_faces: int
    todas_watertight: bool
    normais_consistentes: bool
    geometrias_nao_watertight: list[str] = field(default_factory=list)
    tamanho_bytes: int | None = None
    caminho: str | None = None

    @property
    def valido_basico(self) -> bool:
        return (
            self.num_geometrias > 0
            and self.total_vertices > 0
            and self.total_faces > 0
        )


def _extrair_malhas(
    objeto: trimesh.Trimesh | trimesh.Scene,
) -> dict[str, trimesh.Trimesh]:
    if isinstance(objeto, trimesh.Trimesh):
        return {"malha": objeto}
    if isinstance(objeto, trimesh.Scene):
        return {
            nome: geom
            for nome, geom in objeto.geometry.items()
            if isinstance(geom, trimesh.Trimesh)
        }
    raise TypeError(f"Tipo geométrico não suportado: {type(objeto).__name__}")


def validar_geometria(
    objeto: trimesh.Trimesh | trimesh.Scene,
) -> ResultadoValidacao:
    """Inspeciona contagem de vértices/faces, watertight e consistência de normais."""
    malhas = _extrair_malhas(objeto)
    total_vertices = 0
    total_faces = 0
    nao_watertight: list[str] = []
    todas_consistentes = True

    for nome, malha in malhas.items():
        total_vertices += len(malha.vertices)
        total_faces += len(malha.faces)
        if not bool(malha.is_watertight):
            nao_watertight.append(nome)
        if not bool(malha.is_winding_consistent):
            todas_consistentes = False

    return ResultadoValidacao(
        num_geometrias=len(malhas),
        total_vertices=total_vertices,
        total_faces=total_faces,
        todas_watertight=len(malhas) > 0 and len(nao_watertight) == 0,
        normais_consistentes=len(malhas) > 0 and todas_consistentes,
        geometrias_nao_watertight=nao_watertight,
    )


def validar_glb(caminho: str | Path) -> ResultadoValidacao:
    """Carrega um arquivo .glb do disco e valida sua integridade estrutural."""
    arq = Path(caminho)
    if not arq.is_file():
        raise FileNotFoundError(f"Arquivo .glb não encontrado: {arq}")

    tamanho = arq.stat().st_size
    if tamanho == 0:
        raise ValueError(f"Arquivo .glb vazio: {arq}")

    cena = trimesh.load(arq, force="scene")
    resultado = validar_geometria(cena)
    resultado.tamanho_bytes = tamanho
    resultado.caminho = str(arq)
    return resultado
