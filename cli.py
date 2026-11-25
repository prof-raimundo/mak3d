"""CLI profissional do mak3d Studio (`v2.5.0`) com geração em lote YAML/JSON."""

import json
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table
import typer
import yaml

from core.exportador import FORMATOS_SUPORTADOS, exportar_modelo
from core.materiais import ACABAMENTOS_METAL, PRESETS_PBR, obter_materiais
from core.paths import SAIDA_DIR, garantir_diretorio_saida, gerar_caminho_saida
from core.pecas import ConfiguracaoPC, construir_pc_completo
from core.plugins import obter_registro_plugins
from core.validador import validar_geometria
from motor_imagem_v2 import imagem_para_silhueta_solida, imagem_para_solido_relevo
from motor_reconstrucao_360 import detectar_hardware_ia, reconstruir_imagem_360

app = typer.Typer(
    name="mak3d",
    help="mak3d Studio CLI — Geração paramétrica CSG, PC Builder, Imagem->3D, Batch YAML/JSON e API REST.",
    no_args_is_help=True,
)
console = Console()


def _converter_valor(valor: str) -> Any:
    """Converte argumentos `chave=valor` da linha de comando para tipos Python nativos."""
    texto = valor.strip()
    low = texto.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return int(texto)
    except ValueError:
        pass
    try:
        return float(texto)
    except ValueError:
        return texto


def _parse_params(pares: list[str] | None) -> dict[str, Any]:
    resultado: dict[str, Any] = {}
    for item in pares or []:
        if "=" not in item:
            raise typer.BadParameter(
                f"Parâmetro inválido '{item}'. Use o formato chave=valor."
            )
        chave, valor = item.split("=", 1)
        resultado[chave.strip()] = _converter_valor(valor)
    return resultado


@app.command("list")
def listar_recursos() -> None:
    """Lista todas as peças (nativas + plugins), presets PBR, formatos e status IA."""
    registro = obter_registro_plugins()
    tabela = Table(title="mak3d Studio — Catálogo de Peças & Plugins")
    tabela.add_column("ID", style="cyan", no_wrap=True)
    tabela.add_column("Nome", style="bold")
    tabela.add_column("Origem", style="magenta")
    tabela.add_column("Parâmetros Padrão")

    for peca in registro.listar_pecas():
        tabela.add_row(
            peca.id,
            peca.nome,
            peca.origem,
            json.dumps(peca.parametros_padrao, ensure_ascii=False),
        )
    console.print(tabela)
    console.print(f"[bold]Presets PBR:[/bold] {', '.join(PRESETS_PBR.keys())}")
    console.print(f"[bold]Acabamentos:[/bold] {', '.join(ACABAMENTOS_METAL.keys())}")
    console.print(f"[bold]Formatos:[/bold] {', '.join(FORMATOS_SUPORTADOS)}")
    console.print(detectar_hardware_ia().formatar_markdown())


@app.command("hardware")
def comando_hardware(
    peca_id: str = typer.Argument(..., help="ID da peça nativa ou plugin (ex: ssd_nvme, gpu, suporte_gpu_rgb)"),
    formato: str = typer.Option("glb", "--formato", "-f", help="Formato: glb, gltf, stl, obj"),
    preset: str = typer.Option("Padrão (Stealth Dark)", "--preset", "-p", help="Preset PBR"),
    acabamento: str = typer.Option("Escovado", "--acabamento", "-a", help="Acabamento metálico"),
    cor_pcb: str | None = typer.Option(None, "--cor-pcb", help="Cor hex PCB (ex: #0A5229)"),
    cor_metal: str | None = typer.Option(None, "--cor-metal", help="Cor hex metal"),
    cor_rgb: str | None = typer.Option(None, "--cor-rgb", help="Cor hex RGB"),
    saida: Path | None = typer.Option(None, "--saida", "-o", help="Caminho de saída"),
    param: list[str] | None = typer.Option(
        None, "--param", help="Parâmetro extra da peça (chave=valor). Repetível."
    ),
) -> None:
    """Gera uma peça paramétrica nativa ou de plugin."""
    registro = obter_registro_plugins()
    try:
        extras = _parse_params(param)
        mats = obter_materiais(
            preset=preset,
            cor_pcb=cor_pcb,
            cor_metal=cor_metal,
            cor_rgb=cor_rgb,
            acabamento_metal=acabamento,
        )
        cena = registro.construir_peca(peca_id, materiais=mats, **extras)
        destino = saida or gerar_caminho_saida(peca_id, extensao=formato)
        arquivo = exportar_modelo(cena, destino, formato=formato)
    except Exception as exc:
        console.print(f"[red]Erro:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    res = validar_geometria(cena)
    console.print(
        f"[green]Gerado:[/green] {arquivo} | "
        f"{res.total_faces:,} triângulos | Watertight={res.todas_watertight} | "
        f"Volume={res.volume_cm3:.2f} cm³"
    )


@app.command("pc-build")
def comando_pc_build(
    gabinete: str = typer.Option("Mid-Tower ATX", "--gabinete", help="Mid-Tower ATX ou Compacto mATX"),
    placa_mae: str = typer.Option("ATX", "--placa-mae", help="ATX ou mATX"),
    ram: int = typer.Option(2, "--ram", help="Quantidade de módulos RAM (0, 1, 2 ou 4)"),
    ram_rgb: bool = typer.Option(True, "--ram-rgb/--no-ram-rgb"),
    ssd: bool = typer.Option(True, "--ssd/--no-ssd"),
    hd: str = typer.Option("3.5", "--hd", help="3.5, 2.5 ou Nenhum"),
    gpu_fans: int = typer.Option(3, "--gpu-fans", help="0 (sem GPU), 2 ou 3"),
    coolers_frontais: int = typer.Option(3, "--coolers-frontais"),
    cooler_traseiro: bool = typer.Option(True, "--cooler-traseiro/--no-cooler-traseiro"),
    water_cooler: bool = typer.Option(True, "--water-cooler/--no-water-cooler"),
    psu: bool = typer.Option(True, "--psu/--no-psu"),
    vidro: bool = typer.Option(True, "--vidro/--no-vidro"),
    explosao: float = typer.Option(0.0, "--explosao", help="0.0 (Montado) a 1.0 (Explodido)"),
    preset: str = typer.Option("Padrão (Stealth Dark)", "--preset"),
    acabamento: str = typer.Option("Escovado", "--acabamento"),
    formato: str = typer.Option("glb", "--formato", "-f"),
    saida: Path | None = typer.Option(None, "--saida", "-o"),
) -> None:
    """Monta e exporta um PC completo com validação de compatibilidade."""
    cfg = ConfiguracaoPC(
        formato_gabinete=gabinete,
        formato_placa_mae=placa_mae,
        qtd_ram=ram,
        ram_rgb=ram_rgb,
        incluir_ssd_nvme=ssd,
        formato_hd=hd,
        gpu_fans=gpu_fans,
        qtd_coolers_frontais=coolers_frontais,
        incluir_cooler_traseiro=cooler_traseiro,
        incluir_water_cooler=water_cooler,
        incluir_psu=psu,
        incluir_vidro_lateral=vidro,
        fator_explosao=explosao,
    )
    try:
        mats = obter_materiais(preset=preset, acabamento_metal=acabamento)
        cena, rel = construir_pc_completo(cfg=cfg, materiais=mats)
        destino = saida or gerar_caminho_saida(
            f"pc_{placa_mae.lower()}", extensao=formato
        )
        arquivo = exportar_modelo(cena, destino, formato=formato)
    except Exception as exc:
        console.print(f"[red]Erro:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    res = validar_geometria(cena)
    console.print(rel.formatar_markdown())
    console.print(
        f"[green]PC montado:[/green] {arquivo} | "
        f"{res.num_geometrias} geometrias | {res.total_faces:,} triângulos | Watertight={res.todas_watertight}"
    )


@app.command("image")
def comando_image(
    arquivo_imagem: Path = typer.Argument(..., exists=True, help="Caminho da imagem (.jpg / .png)"),
    modo: str = typer.Option("relevo", "--modo", "-m", help="relevo, cad ou 360"),
    depth_ai: bool = typer.Option(False, "--depth-ai/--no-depth-ai", help="Usar Depth Anything V2"),
    rembg: bool = typer.Option(False, "--rembg/--no-rembg", help="Remover fundo com rembg"),
    largura_cm: float = typer.Option(12.0, "--largura-cm"),
    resolucao: int = typer.Option(120, "--resolucao"),
    formato: str = typer.Option("glb", "--formato", "-f"),
    saida: Path | None = typer.Option(None, "--saida", "-o"),
) -> None:
    """Converte uma imagem 2D em sólido 3D (modo relevo, cad ou 360° volumétrico)."""
    modo_norm = modo.strip().lower()
    try:
        if modo_norm == "relevo":
            malha = imagem_para_solido_relevo(
                arquivo_imagem,
                largura_cm=largura_cm,
                resolucao=resolucao,
                remover_fundo=rembg,
                usar_depth_ai=depth_ai,
            )
        elif modo_norm == "cad":
            malha = imagem_para_silhueta_solida(
                arquivo_imagem,
                largura_cm=largura_cm,
                remover_fundo=rembg,
            )
        elif modo_norm == "360":
            res360 = reconstruir_imagem_360(
                arquivo_imagem,
                dimensao_max_cm=largura_cm,
                resolucao_voxel=min(128, max(32, resolucao)),
                remover_fundo=rembg,
                usar_depth_ai=depth_ai,
            )
            malha = res360.malha
        else:
            raise ValueError("modo deve ser 'relevo', 'cad' ou '360'.")

        destino = saida or gerar_caminho_saida(
            f"{arquivo_imagem.stem}_{modo_norm}", extensao=formato
        )
        arquivo = exportar_modelo(malha, destino, formato=formato)
    except Exception as exc:
        console.print(f"[red]Erro:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    res = validar_geometria(malha)
    console.print(
        f"[green]Convertido ({modo_norm}):[/green] {arquivo} | "
        f"{res.total_faces:,} triângulos | Watertight={res.todas_watertight}"
    )


def executar_lote_manifesto(
    manifesto_path: Path, diretorio_saida: Path | None = None
) -> dict[str, Any]:
    """Executa um manifesto YAML ou JSON gerando múltiplos SKUs e um relatório JSON."""
    conteudo = manifesto_path.read_text(encoding="utf-8")
    if manifesto_path.suffix.lower() == ".json":
        dados = json.loads(conteudo)
    else:
        dados = yaml.safe_load(conteudo)

    if not isinstance(dados, dict) or not isinstance(dados.get("itens"), list):
        raise ValueError("O manifesto deve ser um objeto contendo a lista 'itens'.")

    pasta_out = garantir_diretorio_saida(
        diretorio_saida or dados.get("diretorio_saida") or (SAIDA_DIR / "batch")
    )
    registro = obter_registro_plugins()
    resultados: list[dict[str, Any]] = []

    for idx, item in enumerate(dados["itens"], start=1):
        tipo = str(item.get("tipo", "hardware")).strip().lower()
        nome_arq = str(item.get("nome") or f"item_{idx:03d}")
        formato = str(item.get("formato", "glb")).strip().lower()
        preset = str(item.get("preset_pbr", "Padrão (Stealth Dark)"))
        acab = str(item.get("acabamento_metal", "Escovado"))

        mats = obter_materiais(
            preset=preset,
            cor_pcb=item.get("cor_pcb"),
            cor_metal=item.get("cor_metal"),
            cor_rgb=item.get("cor_rgb"),
            acabamento_metal=acab,
        )

        if tipo == "hardware":
            peca_id = str(item["peca_id"])
            params = dict(item.get("parametros") or {})
            objeto = registro.construir_peca(peca_id, materiais=mats, **params)
        elif tipo == "pc_build":
            cfg = ConfiguracaoPC(**dict(item.get("config") or {}))
            objeto, _ = construir_pc_completo(cfg=cfg, materiais=mats)
        elif tipo == "image":
            img_ref = Path(item["imagem"])
            if not img_ref.is_absolute():
                img_ref = (manifesto_path.parent / img_ref).resolve()
            modo = str(item.get("modo", "relevo")).lower()
            if modo == "cad":
                objeto = imagem_para_silhueta_solida(
                    img_ref,
                    largura_cm=float(item.get("largura_cm", 12.0)),
                    remover_fundo=bool(item.get("remover_fundo", False)),
                )
            elif modo == "360":
                objeto = reconstruir_imagem_360(
                    img_ref,
                    dimensao_max_cm=float(item.get("largura_cm", 15.0)),
                    resolucao_voxel=int(item.get("resolucao", 64)),
                    remover_fundo=bool(item.get("remover_fundo", False)),
                    usar_depth_ai=bool(item.get("usar_depth_ai", False)),
                ).malha
            else:
                objeto = imagem_para_solido_relevo(
                    img_ref,
                    largura_cm=float(item.get("largura_cm", 12.0)),
                    resolucao=int(item.get("resolucao", 100)),
                    remover_fundo=bool(item.get("remover_fundo", False)),
                    usar_depth_ai=bool(item.get("usar_depth_ai", False)),
                )
        else:
            raise ValueError(f"Tipo de item batch inválido: '{tipo}'.")

        destino = pasta_out / f"{nome_arq}.{formato}"
        arquivo = exportar_modelo(objeto, destino, formato=formato)
        val = validar_geometria(objeto)
        resultados.append({
            "nome": nome_arq,
            "tipo": tipo,
            "arquivo": str(arquivo),
            "formato": formato,
            "faces": val.total_faces,
            "watertight": val.todas_watertight,
            "volume_cm3": round(val.volume_cm3, 3),
            "tamanho_bytes": arquivo.stat().st_size,
        })

    relatorio = {
        "manifesto": str(manifesto_path),
        "diretorio_saida": str(pasta_out),
        "total_gerados": len(resultados),
        "itens": resultados,
    }
    relatorio_path = pasta_out / "relatorio_batch.json"
    relatorio_path.write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    relatorio["relatorio_json"] = str(relatorio_path)
    return relatorio


@app.command("batch")
def comando_batch(
    manifesto: Path = typer.Argument(..., exists=True, help="Arquivo YAML ou JSON de lote"),
    saida_dir: Path | None = typer.Option(None, "--saida-dir", "-o", help="Diretório de saída"),
) -> None:
    """Processa um catálogo inteiro em lote a partir de YAML ou JSON."""
    try:
        rel = executar_lote_manifesto(manifesto, diretorio_saida=saida_dir)
    except Exception as exc:
        console.print(f"[red]Erro no lote:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    tabela = Table(title=f"Lote Concluído — {rel['total_gerados']} modelo(s)")
    tabela.add_column("Nome", style="cyan")
    tabela.add_column("Tipo")
    tabela.add_column("Formato")
    tabela.add_column("Triângulos", justify="right")
    tabela.add_column("Watertight")
    for it in rel["itens"]:
        tabela.add_row(
            it["nome"],
            it["tipo"],
            it["formato"].upper(),
            f"{it['faces']:,}",
            "Sim" if it["watertight"] else "Não",
        )
    console.print(tabela)
    console.print(f"[green]Relatório salvo em:[/green] {rel['relatorio_json']}")


@app.command("serve")
def comando_serve(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port"),
) -> None:
    """Inicia a API REST headless (FastAPI + Uvicorn)."""
    import uvicorn

    console.print(f"[green]Iniciando mak3d API em http://{host}:{port}/docs[/green]")
    uvicorn.run("api.server:app", host=host, port=port, reload=False)


@app.command("studio")
def comando_studio() -> None:
    """Inicia a interface visual Gradio (mak3d Studio)."""
    from app_mak3d import app as gradio_app

    gradio_app.launch(inbrowser=True)


if __name__ == "__main__":
    app()
