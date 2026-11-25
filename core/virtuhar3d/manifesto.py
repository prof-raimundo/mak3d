"""Leitor e validador do manifesto YAML fonte única de assets VIRTUHAR3D."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import yaml


@dataclass(frozen=True)
class PontoEncaixeSpec:
    nome: str
    posicao_m: tuple[float, float, float]
    eixo_y: tuple[float, float, float] = (0.0, 1.0, 0.0)
    eixo_z: tuple[float, float, float] = (0.0, 0.0, 1.0)


@dataclass(frozen=True)
class CaixaEsperadaSpec:
    x: float
    y: float
    z: float
    tolerancia: float = 0.05


@dataclass(frozen=True)
class AssetSpec:
    id: str
    tipo: str
    gerador: str
    arquivo: str
    fase: str
    triangulos_max: int
    tamanho_max_bytes: int
    textura_max_px: int
    materiais_max: int
    solido: bool
    origem: str
    caixa_esperada_m: CaixaEsperadaSpec
    pontos: tuple[PontoEncaixeSpec, ...]
    nos_animaveis: tuple[str, ...] = ()
    parametros: dict[str, Any] = field(default_factory=dict)
    pecas_json: dict[str, Any] = field(default_factory=dict)
    medidas_conferidas: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class ManifestoVirtuhar3D:
    schema_version: str
    semente: int
    constantes: dict[str, float]
    licenca_padrao: dict[str, str]
    assets: tuple[AssetSpec, ...]
    caminho_origem: str = ""

    def obter_asset(self, asset_id: str) -> AssetSpec:
        for a in self.assets:
            if a.id == asset_id:
                return a
        raise KeyError(f"Asset '{asset_id}' não encontrado no manifesto.")


def _vec3(valores: Any, campo: str) -> tuple[float, float, float]:
    if not isinstance(valores, (list, tuple)) or len(valores) != 3:
        raise ValueError(f"Campo '{campo}' deve ser um vetor [x, y, z].")
    return (float(valores[0]), float(valores[1]), float(valores[2]))


def carregar_manifesto(caminho: str | Path) -> ManifestoVirtuhar3D:
    """Carrega e valida estruturalmente o manifesto YAML de assets VIRTUHAR3D."""
    arq = Path(caminho)
    if not arq.is_file():
        raise FileNotFoundError(f"Manifesto não encontrado: {arq}")

    raw = yaml.safe_load(arq.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Manifesto YAML inválido (esperado objeto raiz).")

    for obrigatorio in ("schemaVersion", "gerador", "licencaPadrao", "assets"):
        if obrigatorio not in raw:
            raise ValueError(f"Campo obrigatório ausente no manifesto: '{obrigatorio}'.")

    assets_raw = raw["assets"]
    if not isinstance(assets_raw, list) or not assets_raw:
        raise ValueError("Campo 'assets' deve ser uma lista não vazia.")

    specs: list[AssetSpec] = []
    ids_vistos: set[str] = set()

    for idx, item in enumerate(assets_raw):
        if not isinstance(item, dict):
            raise ValueError(f"Asset #{idx} inválido no manifesto.")
        for req in (
            "id",
            "tipo",
            "gerador",
            "arquivo",
            "triangulosMax",
            "tamanhoMaxBytes",
            "texturaMaxPx",
            "materiaisMax",
            "caixaEsperadaM",
            "pontos",
        ):
            if req not in item:
                raise ValueError(
                    f"Asset '{item.get('id', idx)}' sem campo obrigatório '{req}'."
                )

        aid = str(item["id"]).strip()
        if aid in ids_vistos:
            raise ValueError(f"ID duplicado no manifesto: '{aid}'.")
        ids_vistos.add(aid)

        cx = item["caixaEsperadaM"]
        caixa = CaixaEsperadaSpec(
            x=float(cx["x"]),
            y=float(cx["y"]),
            z=float(cx["z"]),
            tolerancia=float(cx.get("tolerancia", 0.05)),
        )

        pontos = tuple(
            PontoEncaixeSpec(
                nome=str(p["nome"]),
                posicao_m=_vec3(p["posicaoM"], f"{aid}.{p['nome']}.posicaoM"),
                eixo_y=_vec3(p.get("y", [0, 1, 0]), f"{aid}.{p['nome']}.y"),
                eixo_z=_vec3(p.get("z", [0, 0, 1]), f"{aid}.{p['nome']}.z"),
            )
            for p in item["pontos"]
        )

        specs.append(
            AssetSpec(
                id=aid,
                tipo=str(item["tipo"]),
                gerador=str(item["gerador"]),
                arquivo=str(item["arquivo"]),
                fase=str(item.get("fase", "MVP")),
                triangulos_max=int(item["triangulosMax"]),
                tamanho_max_bytes=int(item["tamanhoMaxBytes"]),
                textura_max_px=int(item["texturaMaxPx"]),
                materiais_max=int(item["materiaisMax"]),
                solido=bool(item.get("solido", True)),
                origem=str(item.get("origem", "")),
                caixa_esperada_m=caixa,
                pontos=pontos,
                nos_animaveis=tuple(str(n) for n in item.get("nosAnimaveis", [])),
                parametros=dict(item.get("parametros") or {}),
                pecas_json=dict(item.get("pecasJson") or {}),
                medidas_conferidas=tuple(item.get("medidasConferidas") or []),
            )
        )

    constantes = {k: float(v) for k, v in (raw.get("constantes") or {}).items()}
    licenca = {k: str(v) for k, v in raw["licencaPadrao"].items()}

    return ManifestoVirtuhar3D(
        schema_version=str(raw["schemaVersion"]),
        semente=int(raw["gerador"].get("semente", 20261125)),
        constantes=constantes,
        licenca_padrao=licenca,
        assets=tuple(specs),
        caminho_origem=str(arq),
    )
