from dataclasses import dataclass, field
from pathlib import Path
import trimesh


@dataclass
class ResultadoValidacao:
    """Resumo de integridade geométrica e telemetria de uma malha, cena ou arquivo 3D."""

    num_geometrias: int
    total_vertices: int
    total_faces: int
    todas_watertight: bool
    normais_consistentes: bool
    geometrias_nao_watertight: list[str] = field(default_factory=list)
    dimensoes_cm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    volume_cm3: float = 0.0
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
    """Inspeciona vértices/faces, dimensões, volume, watertight e consistência de normais."""
    malhas = _extrair_malhas(objeto)
    total_vertices = 0
    total_faces = 0
    volume_total = 0.0
    nao_watertight: list[str] = []
    todas_consistentes = True

    for nome, malha in malhas.items():
        total_vertices += len(malha.vertices)
        total_faces += len(malha.faces)
        eh_watertight = bool(malha.is_watertight)
        if not eh_watertight:
            nao_watertight.append(nome)
        else:
            volume_total += abs(float(malha.volume))
        if not bool(malha.is_winding_consistent):
            todas_consistentes = False

    extents = getattr(objeto, "extents", None)
    if extents is not None and len(extents) == 3:
        dims = (float(extents[0]), float(extents[1]), float(extents[2]))
    else:
        dims = (0.0, 0.0, 0.0)

    return ResultadoValidacao(
        num_geometrias=len(malhas),
        total_vertices=total_vertices,
        total_faces=total_faces,
        todas_watertight=len(malhas) > 0 and len(nao_watertight) == 0,
        normais_consistentes=len(malhas) > 0 and todas_consistentes,
        geometrias_nao_watertight=nao_watertight,
        dimensoes_cm=dims,
        volume_cm3=volume_total,
    )


def validar_glb(caminho: str | Path) -> ResultadoValidacao:
    """Carrega um arquivo 3D (`.glb`, `.gltf`, `.stl`, `.obj`) e valida sua integridade."""
    arq = Path(caminho)
    if not arq.is_file():
        raise FileNotFoundError(f"Arquivo 3D não encontrado: {arq}")

    tamanho = arq.stat().st_size
    if tamanho == 0:
        raise ValueError(f"Arquivo 3D vazio: {arq}")

    cena = trimesh.load(arq, force="scene")
    resultado = validar_geometria(cena)
    resultado.tamanho_bytes = tamanho
    resultado.caminho = str(arq)
    return resultado


def formatar_telemetria_markdown(
    res: ResultadoValidacao,
    formato: str = "glb",
    tamanho_export_bytes: int | None = None,
    extra: str = "",
) -> str:
    """Formata métricas da malha em Markdown compacto para exibição na UI."""
    tamanho = tamanho_export_bytes if tamanho_export_bytes is not None else (res.tamanho_bytes or 0)
    tamanho_kb = tamanho / 1024.0
    status_wt = "Sim (Watertight)" if res.todas_watertight else "Não"
    dx, dy, dz = res.dimensoes_cm

    if formato.lower() == "stl":
        dim_txt = f"{dx * 10:.1f} × {dy * 10:.1f} × {dz * 10:.1f} mm"
    else:
        dim_txt = f"{dx:.2f} × {dy:.2f} × {dz:.2f} cm"

    partes = [
        f"**Malha:** {res.num_geometrias} geom. | {res.total_vertices:,} vért. | {res.total_faces:,} tri.",
        f"**Dimensões:** {dim_txt}",
        f"**Volume:** {res.volume_cm3:.2f} cm³",
        f"**Fechado:** {status_wt}",
        f"**Saída ({formato.upper()}):** {tamanho_kb:.1f} KB",
    ]
    if extra:
        partes.append(extra)
    return " | ".join(partes)
