"""Pipeline de produção de assets 3D normativos (CC0) para o projeto VIRTUHAR3D."""

from core.virtuhar3d.exportador_glb import (
    MaterialAtlasSpec,
    SubMalhaExport,
    exportar_glb_virtuhar3d,
)
from core.virtuhar3d.manifesto import (
    AssetSpec,
    CaixaEsperadaSpec,
    ManifestoVirtuhar3D,
    PontoEncaixeSpec,
    carregar_manifesto,
)
from core.virtuhar3d.pecas_json_gen import gerar_fragmento_pecas_json
from core.virtuhar3d.pecas_mvp import construir_asset_manifesto
from core.virtuhar3d.validador_ac import (
    RelatorioAsset,
    ResultadoCriterio,
    salvar_relatorios_validacao,
    validar_asset_glb,
)

__all__ = [
    "AssetSpec",
    "CaixaEsperadaSpec",
    "ManifestoVirtuhar3D",
    "MaterialAtlasSpec",
    "PontoEncaixeSpec",
    "RelatorioAsset",
    "ResultadoCriterio",
    "SubMalhaExport",
    "carregar_manifesto",
    "construir_asset_manifesto",
    "exportar_glb_virtuhar3d",
    "gerar_fragmento_pecas_json",
    "salvar_relatorios_validacao",
    "validar_asset_glb",
]
