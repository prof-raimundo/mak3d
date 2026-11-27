"""Gerador de fragmentos `pecas.json` aderente ao schema Zod do VIRTUHAR3D (`content/src/schemas.ts`)."""

import json
from pathlib import Path
from typing import Any

from core.virtuhar3d.manifesto import AssetSpec, ManifestoVirtuhar3D


def montar_entrada_peca(spec: AssetSpec, manifesto: ManifestoVirtuhar3D) -> dict[str, Any]:
    """Monta um item compatível com `PecaSchema` (`virtuhar3d/content/src/schemas.ts`)."""
    pj = spec.pecas_json
    if not pj:
        raise ValueError(f"Asset '{spec.id}' não possui bloco 'pecasJson' no manifesto.")

    lic = manifesto.licenca_padrao
    consumo_raw = pj.get("consumoW", 0)
    consumo_f = float(consumo_raw)
    consumo_val: int | float = int(consumo_f) if consumo_f.is_integer() else consumo_f
    return {
        "id": spec.id,
        "nome": str(pj["nome"]),
        "tipo": spec.tipo,
        "modelo3d": spec.arquivo,
        "pontosDeEncaixe": list(pj["pontosDeEncaixe"]),
        "sensivelESD": bool(pj.get("sensivelESD", False)),
        "consumoW": consumo_val,
        "atributos": dict(pj.get("atributos") or {}),
        "textoAlternativo": str(pj["textoAlternativo"]),
        "descricao": str(pj["descricao"]),
        "licenca": {
            "tipo": str(lic["tipo"]),
            "autor": str(lic["autor"]),
            "origem": str(lic["origem"]),
            "url": str(lic["url"]),
        },
    }


def gerar_fragmento_pecas_json(
    manifesto: ManifestoVirtuhar3D, caminho_saida: str | Path | None = None
) -> dict[str, Any]:
    """Gera o fragmento `pecas_fragmento.json` pronto para conferência/fusão no VIRTUHAR3D (ignora auxiliares sem pecasJson)."""
    payload = {
        "schemaVersion": manifesto.schema_version,
        "pecas": [
            montar_entrada_peca(spec, manifesto)
            for spec in manifesto.assets
            if spec.pecas_json
        ],
    }
    if caminho_saida is not None:
        destino = Path(caminho_saida)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return payload
