"""Sistema de registro e carregamento dinâmico de plugins de peças 3D."""

from collections.abc import Callable
from dataclasses import dataclass, field
import importlib.util
from pathlib import Path
from typing import Any

import trimesh
from trimesh.visual.material import PBRMaterial

from core.materiais import obter_materiais
from core.paths import BASE_DIR
from core.pecas import (
    construir_cooler,
    construir_fonte_psu,
    construir_gabinete,
    construir_gpu,
    construir_hard_disk,
    construir_memoria_ram,
    construir_placa_mae,
    construir_ssd_nvme,
    construir_water_cooler,
)

PLUGINS_DIR = BASE_DIR / "plugins"


@dataclass(frozen=True)
class PluginPeca:
    """Metadados e construtor de uma peça paramétrica (nativa ou plugin externo)."""

    id: str
    nome: str
    descricao: str
    construtor: Callable[..., trimesh.Scene | trimesh.Trimesh]
    parametros_padrao: dict[str, Any] = field(default_factory=dict)
    origem: str = "builtin"


class RegistroPlugins:
    """Catálogo extensível que unifica peças nativas e plugins carregados em runtime."""

    def __init__(self) -> None:
        self._pecas: dict[str, PluginPeca] = {}
        self._registrar_nativos()

    def _registrar_nativos(self) -> None:
        nativos = [
            PluginPeca(
                id="hd_35",
                nome='Hard Disk (HD 3.5" Desktop)',
                descricao="HD 3.5 polegadas detalhado com PCB, SATA, prato espelhado e atuador.",
                construtor=lambda materiais=None, **kw: construir_hard_disk(
                    formato="3.5", materiais=materiais, **kw
                ),
            ),
            PluginPeca(
                id="hd_25",
                nome='Hard Disk (HD 2.5" Notebook)',
                descricao="HD 2.5 polegadas compacto com conectores SATA e materiais PBR.",
                construtor=lambda materiais=None, **kw: construir_hard_disk(
                    formato="2.5", materiais=materiais, **kw
                ),
            ),
            PluginPeca(
                id="ssd_nvme",
                nome="SSD NVMe M.2 2280",
                descricao="SSD NVMe M.2 2280 com furo M2 e entalhe M-Key via Manifold3D.",
                construtor=construir_ssd_nvme,
            ),
            PluginPeca(
                id="memoria_ram",
                nome="Memória RAM DDR4/DDR5",
                descricao="Módulo DIMM com chanfro, travas laterais e barra RGB opcional.",
                construtor=construir_memoria_ram,
                parametros_padrao={"rgb": True},
            ),
            PluginPeca(
                id="cooler_120mm",
                nome="Cooler 120mm",
                descricao="Ventoinha 120mm com moldura escavada CSG e pás inclinadas.",
                construtor=construir_cooler,
                parametros_padrao={"num_pas": 9},
            ),
            PluginPeca(
                id="gpu",
                nome="Placa de Vídeo (GPU)",
                descricao="GPU Dual/Triple Fan com shroud CSG, heatpipes, PCIe x16 e backplate.",
                construtor=construir_gpu,
                parametros_padrao={"num_fans": 3},
            ),
            PluginPeca(
                id="placa_mae_atx",
                nome="Placa-Mãe ATX",
                descricao="Placa-Mãe ATX (24.4 x 30.5 cm) com VRM, DIMM, PCIe e M.2.",
                construtor=lambda materiais=None, **kw: construir_placa_mae(
                    formato="ATX", materiais=materiais
                ),
            ),
            PluginPeca(
                id="placa_mae_matx",
                nome="Placa-Mãe Micro-ATX (mATX)",
                descricao="Placa-Mãe mATX (24.4 x 24.4 cm) com VRM, DIMM, PCIe e M.2.",
                construtor=lambda materiais=None, **kw: construir_placa_mae(
                    formato="mATX", materiais=materiais
                ),
            ),
            PluginPeca(
                id="fonte_psu",
                nome="Fonte de Alimentação ATX (PSU)",
                descricao="Fonte ATX modular com abertura CSG de ventoinha e conectores.",
                construtor=construir_fonte_psu,
                parametros_padrao={"comprimento_cm": 15.0},
            ),
            PluginPeca(
                id="water_cooler_240",
                nome="Water Cooler AIO 240mm",
                descricao="Sistema AIO 240mm com bloco CPU RGB, radiador e mangueiras.",
                construtor=construir_water_cooler,
            ),
            PluginPeca(
                id="gabinete_atx",
                nome="Gabinete Mid-Tower ATX",
                descricao="Gabinete Mid-Tower com vidro temperado translúcido e shroud PSU.",
                construtor=lambda materiais=None, **kw: construir_gabinete(
                    formato="Mid-Tower ATX", materiais=materiais, **kw
                ),
                parametros_padrao={"incluir_vidro_lateral": True},
            ),
            PluginPeca(
                id="gabinete_matx",
                nome="Gabinete Compacto mATX",
                descricao="Gabinete compacto Micro-ATX com vidro temperado e recortes CSG.",
                construtor=lambda materiais=None, **kw: construir_gabinete(
                    formato="Compacto mATX", materiais=materiais, **kw
                ),
                parametros_padrao={"incluir_vidro_lateral": True},
            ),
        ]
        for peca in nativos:
            self._pecas[peca.id] = peca

    def registrar(self, peca: PluginPeca) -> None:
        """Registra (ou substitui) uma peça no catálogo."""
        chave = peca.id.strip().lower()
        if not chave:
            raise ValueError("id do plugin não pode ser vazio.")
        self._pecas[chave] = PluginPeca(
            id=chave,
            nome=peca.nome,
            descricao=peca.descricao,
            construtor=peca.construtor,
            parametros_padrao=dict(peca.parametros_padrao),
            origem=peca.origem,
        )

    def registrar_peca(
        self,
        id: str,
        nome: str,
        descricao: str = "",
        parametros_padrao: dict[str, Any] | None = None,
        origem: str = "plugin",
    ):
        """Decorator conveniente para módulos de plugin registrarem funções construtoras."""

        def _decorador(fn: Callable[..., trimesh.Scene | trimesh.Trimesh]):
            self.registrar(
                PluginPeca(
                    id=id,
                    nome=nome,
                    descricao=descricao or (fn.__doc__ or "").strip(),
                    construtor=fn,
                    parametros_padrao=parametros_padrao or {},
                    origem=origem,
                )
            )
            return fn

        return _decorador

    def carregar_pasta_plugins(self, pasta: Path | str | None = None) -> list[str]:
        """
        Descobre e carrega todos os módulos `.py` válidos no diretório de plugins.
        Cada módulo deve expor uma função `registrar(registro: RegistroPlugins)`.
        """
        diretorio = Path(pasta).resolve() if pasta is not None else PLUGINS_DIR
        if not diretorio.is_dir():
            return []

        carregados: list[str] = []
        for arquivo in sorted(diretorio.glob("*.py")):
            if arquivo.name.startswith("_"):
                continue

            nome_mod = f"mak3d_plugin_{arquivo.stem}"
            spec = importlib.util.spec_from_file_location(nome_mod, arquivo)
            if spec is None or spec.loader is None:
                continue

            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)
            fn_registrar = getattr(modulo, "registrar", None)
            if callable(fn_registrar):
                antes = set(self._pecas.keys())
                fn_registrar(self)
                novos = sorted(set(self._pecas.keys()) - antes)
                for pid in novos:
                    p = self._pecas[pid]
                    self._pecas[pid] = PluginPeca(
                        id=p.id,
                        nome=p.nome,
                        descricao=p.descricao,
                        construtor=p.construtor,
                        parametros_padrao=p.parametros_padrao,
                        origem=str(arquivo.name),
                    )
                carregados.extend(novos)

        return carregados

    def listar_pecas(self, apenas_plugins: bool = False) -> list[PluginPeca]:
        itens = list(self._pecas.values())
        if apenas_plugins:
            return [p for p in itens if p.origem != "builtin"]
        return itens

    def obter_peca(self, peca_id: str) -> PluginPeca:
        chave = peca_id.strip().lower()
        if chave not in self._pecas:
            raise KeyError(
                f"Peça '{peca_id}' não encontrada. Disponíveis: {sorted(self._pecas)}"
            )
        return self._pecas[chave]

    def construir_peca(
        self,
        peca_id: str,
        materiais: dict[str, PBRMaterial] | None = None,
        **kwargs: Any,
    ) -> trimesh.Scene | trimesh.Trimesh:
        """Instancia a cena 3D de qualquer peça nativa ou plugin pelo seu ID."""
        peca = self.obter_peca(peca_id)
        params = dict(peca.parametros_padrao)
        params.update(kwargs)
        mats = materiais or obter_materiais()
        return peca.construtor(materiais=mats, **params)


_REGISTRO_GLOBAL: RegistroPlugins | None = None


def obter_registro_plugins(recarregar: bool = False) -> RegistroPlugins:
    """Retorna o singleton do registro de plugins já populado com `plugins/`."""
    global _REGISTRO_GLOBAL
    if _REGISTRO_GLOBAL is None or recarregar:
        reg = RegistroPlugins()
        reg.carregar_pasta_plugins()
        _REGISTRO_GLOBAL = reg
    return _REGISTRO_GLOBAL
