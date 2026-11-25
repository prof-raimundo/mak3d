"""Motor de Estimativa de Profundidade Monocular (Fase 2 — Depth Anything V2).

Suporta múltiplos backends:
- `onnx` (padrão): executa `onnx-community/depth-anything-v2-small` diretamente
  sobre `onnxruntime` (leve, compatível com Python 3.14 sem exigir PyTorch).
- `torch` (opcional): executa `depth-anything/Depth-Anything-V2-Small-hf` via
  Hugging Face `transformers` + PyTorch (com aceleração CUDA quando disponível).
"""

import importlib.util
import os
from pathlib import Path

import numpy as np
from PIL import Image

from core.paths import BASE_DIR

ONNX_REPO_ID = "onnx-community/depth-anything-v2-small"
ONNX_FILENAME = "onnx/model.onnx"
TORCH_MODEL_ID = "depth-anything/Depth-Anything-V2-Small-hf"
LOCAL_ONNX_DEFAULT = BASE_DIR / "models" / "depth_anything_v2_small.onnx"

_IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(3, 1, 1)
_IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(3, 1, 1)

_ONNX_SESSION = None
_TORCH_PIPELINE = None


def detectar_backends_disponiveis() -> dict[str, bool]:
    """Verifica quais backends de inferência estão disponíveis no ambiente Python."""
    tem_onnx = importlib.util.find_spec("onnxruntime") is not None
    tem_torch = (
        importlib.util.find_spec("torch") is not None
        and importlib.util.find_spec("transformers") is not None
    )
    return {"onnx": tem_onnx, "torch": tem_torch}


def resolver_backend(backend: str = "auto") -> str:
    """Resolve o backend efetivo (`onnx` ou `torch`) a partir da preferência informada."""
    escolha = backend.strip().lower()
    if escolha not in ("auto", "onnx", "torch"):
        raise ValueError(
            f"Backend inválido: '{backend}'. Use 'auto', 'onnx' ou 'torch'."
        )

    disponiveis = detectar_backends_disponiveis()
    if escolha == "auto":
        if disponiveis["onnx"]:
            return "onnx"
        if disponiveis["torch"]:
            return "torch"
        raise RuntimeError(
            "Nenhum backend de profundidade disponível. Instale `onnxruntime` "
            "(recomendado) ou `torch` + `transformers`."
        )

    if not disponiveis[escolha]:
        if escolha == "onnx":
            raise RuntimeError(
                "Backend 'onnx' indisponível. Instale: pip install onnxruntime huggingface-hub"
            )
        raise RuntimeError(
            "Backend 'torch' indisponível. Instale: pip install torch torchvision transformers accelerate"
        )
    return escolha


def compor_rgb_neutro(
    imagem_pil: Image.Image, cor_fundo: tuple[int, int, int] = (128, 128, 128)
) -> Image.Image:
    """
    Converte uma imagem para RGB compondo áreas transparentes sobre um fundo
    cinza neutro, evitando ruído de pixels invisíveis na estimativa de profundidade.
    """
    if imagem_pil.mode != "RGBA":
        return imagem_pil.convert("RGB")
    fundo = Image.new("RGBA", imagem_pil.size, (*cor_fundo, 255))
    composta = Image.alpha_composite(fundo, imagem_pil)
    return composta.convert("RGB")


def calcular_dimensoes_multiplo_14(
    largura: int, altura: int, lado_maximo: int = 518
) -> tuple[int, int]:
    """
    Calcula dimensões `(w_infer, h_infer)` proporcionais múltiplas de 14
    (tamanho de patch do backbone DINOv2 no Depth Anything V2).
    """
    if largura <= 0 or altura <= 0:
        raise ValueError("Largura e altura devem ser positivas.")
    if lado_maximo < 14:
        raise ValueError("lado_maximo deve ser pelo menos 14.")

    escala = float(lado_maximo) / float(max(largura, altura))
    w_alvo = max(14, int(round((largura * escala) / 14.0)) * 14)
    h_alvo = max(14, int(round((altura * escala) / 14.0)) * 14)
    return w_alvo, h_alvo


def preparar_tensor_onnx(
    imagem_pil: Image.Image,
    largura_entrada: int,
    altura_entrada: int,
) -> np.ndarray:
    """Pré-processa uma imagem PIL para tensor NCHW float32 normalizado (ImageNet)."""
    img_rgb = compor_rgb_neutro(imagem_pil)
    img_redim = img_rgb.resize(
        (largura_entrada, altura_entrada), Image.Resampling.BICUBIC
    )
    arr = np.asarray(img_redim, dtype=np.float32) / 255.0
    chw = np.transpose(arr, (2, 0, 1))
    norm = (chw - _IMAGENET_MEAN) / _IMAGENET_STD
    return np.expand_dims(norm, axis=0).astype(np.float32, copy=False)


def _resolver_caminho_onnx() -> str:
    """Localiza o modelo ONNX localmente ou baixa automaticamente via Hugging Face Hub."""
    env_path = os.environ.get("MAK3D_DEPTH_ONNX_PATH", "").strip()
    if env_path:
        caminho = Path(env_path)
        if not caminho.is_file():
            raise FileNotFoundError(
                f"Arquivo ONNX indicado em MAK3D_DEPTH_ONNX_PATH não encontrado: {caminho}"
            )
        return str(caminho)

    if LOCAL_ONNX_DEFAULT.is_file():
        return str(LOCAL_ONNX_DEFAULT)

    try:
        from huggingface_hub import hf_hub_download

        return hf_hub_download(repo_id=ONNX_REPO_ID, filename=ONNX_FILENAME)
    except Exception as exc:
        raise RuntimeError(
            "Não foi possível baixar o modelo Depth Anything V2 ONNX "
            f"({ONNX_REPO_ID}/{ONNX_FILENAME}). Conecte-se à internet na primeira "
            f"execução para popular o cache local ou defina MAK3D_DEPTH_ONNX_PATH. "
            f"Detalhe: {exc}"
        ) from exc


def obter_sessao_onnx():
    """Carrega e mantém em cache singleton a sessão ONNX Runtime do Depth Anything V2."""
    global _ONNX_SESSION
    if _ONNX_SESSION is None:
        import onnxruntime as ort

        caminho_modelo = _resolver_caminho_onnx()
        disponiveis = ort.get_available_providers()
        prioridade = [
            "CUDAExecutionProvider",
            "DmlExecutionProvider",
            "CPUExecutionProvider",
        ]
        providers = [p for p in prioridade if p in disponiveis] or disponiveis
        _ONNX_SESSION = ort.InferenceSession(caminho_modelo, providers=providers)
    return _ONNX_SESSION


def obter_pipeline_torch():
    """Carrega e mantém em cache singleton o pipeline Transformers/PyTorch."""
    global _TORCH_PIPELINE
    if _TORCH_PIPELINE is None:
        import torch
        from transformers import pipeline

        dispositivo = 0 if torch.cuda.is_available() else -1
        _TORCH_PIPELINE = pipeline(
            task="depth-estimation",
            model=TORCH_MODEL_ID,
            device=dispositivo,
        )
    return _TORCH_PIPELINE


def _inferir_profundidade_bruta_onnx(
    imagem_pil: Image.Image, lado_maximo: int = 518
) -> np.ndarray:
    """Executa inferência no backend ONNX Runtime e retorna matriz 2D no tamanho original."""
    sessao = obter_sessao_onnx()
    entrada_meta = sessao.get_inputs()[0]
    nome_entrada = entrada_meta.name
    shape_meta = entrada_meta.shape

    # Se o modelo ONNX tiver H e W fixos, respeita; caso contrário usa múltiplo de 14 proporcional
    h_fixo = shape_meta[2] if len(shape_meta) >= 4 and isinstance(shape_meta[2], int) else None
    w_fixo = shape_meta[3] if len(shape_meta) >= 4 and isinstance(shape_meta[3], int) else None
    if h_fixo and w_fixo:
        w_in, h_in = w_fixo, h_fixo
    else:
        w_in, h_in = calcular_dimensoes_multiplo_14(
            imagem_pil.width, imagem_pil.height, lado_maximo=lado_maximo
        )

    tensor = preparar_tensor_onnx(imagem_pil, w_in, h_in)
    saida = sessao.run(None, {nome_entrada: tensor})[0]
    mapa_2d = np.squeeze(saida).astype(np.float32)
    if mapa_2d.ndim != 2:
        raise ValueError(f"Saída inesperada do modelo ONNX: shape={saida.shape}")

    # Redimensiona mantendo precisão float32 para as dimensões da imagem de entrada
    img_float = Image.fromarray(mapa_2d, mode="F").resize(
        imagem_pil.size, Image.Resampling.BILINEAR
    )
    return np.asarray(img_float, dtype=np.float32)


def _inferir_profundidade_bruta_torch(imagem_pil: Image.Image) -> np.ndarray:
    """Executa inferência no backend PyTorch/Transformers e retorna matriz 2D float32."""
    pipe = obter_pipeline_torch()
    img_rgb = compor_rgb_neutro(imagem_pil)
    resultado = pipe(img_rgb)

    if "predicted_depth" in resultado and resultado["predicted_depth"] is not None:
        tensor_pred = resultado["predicted_depth"]
        mapa_raw = np.squeeze(tensor_pred.detach().cpu().numpy()).astype(np.float32)
        img_float = Image.fromarray(mapa_raw, mode="F").resize(
            imagem_pil.size, Image.Resampling.BILINEAR
        )
        return np.asarray(img_float, dtype=np.float32)

    depth_img = resultado["depth"].resize(imagem_pil.size, Image.Resampling.BILINEAR)
    return np.asarray(depth_img, dtype=np.float32)


def normalizar_mapa_profundidade(
    mapa: np.ndarray,
    mascara_alfa: np.ndarray | None = None,
    percentis: tuple[float, float] = (2.0, 98.0),
    gama: float = 1.0,
    inverter: bool = False,
) -> np.ndarray:
    """
    Normaliza um mapa de profundidade 2D para `[0.0, 1.0]` de forma robusta:
    - Calcula o intervalo útil (percentis) **apenas nos pixels do objeto** (`alfa > 0.5`),
      impedindo que o fundo transparente achate o relevo.
    - Aplica curva de contraste (`gama`) e inversão opcional (`inverter`).
    """
    arr = np.asarray(mapa, dtype=np.float32)
    if arr.ndim != 2:
        raise ValueError(f"Esperado mapa 2D, recebido shape={arr.shape}")
    if gama <= 0:
        raise ValueError("gama deve ser maior que zero.")

    p_low, p_high = percentis
    if mascara_alfa is not None:
        alfa = np.clip(np.asarray(mascara_alfa, dtype=np.float32), 0.0, 1.0)
        ativos = arr[alfa > 0.5]
        amostra = ativos if ativos.size >= 4 else arr.ravel()
    else:
        alfa = None
        amostra = arr.ravel()

    d_min = float(np.percentile(amostra, p_low))
    d_max = float(np.percentile(amostra, p_high))
    if d_max - d_min <= 1e-6:
        d_min, d_max = float(amostra.min()), float(amostra.max())

    if d_max - d_min > 1e-6:
        norm = np.clip((arr - d_min) / (d_max - d_min), 0.0, 1.0)
    else:
        norm = np.zeros_like(arr, dtype=np.float32)

    if inverter:
        norm = 1.0 - norm

    if abs(gama - 1.0) > 1e-6:
        norm = np.power(np.clip(norm, 0.0, 1.0), float(gama))

    if alfa is not None:
        norm = norm * alfa

    return norm.astype(np.float32, copy=False)


def gerar_preview_profundidade(
    mapa_norm: np.ndarray, mascara_alfa: np.ndarray | None = None
) -> Image.Image:
    """
    Converte um mapa de profundidade normalizado `[0.0, 1.0]` em uma imagem PIL RGB
    com paleta perceptual de alto contraste (azul escuro -> roxo -> laranja -> amarelo)
    para visualização na interface Gradio.
    """
    z = np.clip(np.asarray(mapa_norm, dtype=np.float32), 0.0, 1.0)

    # Paleta perceptual inspirada no colormap Inferno (5 paradas)
    paradas = np.array([0.0, 0.25, 0.5, 0.75, 1.0], dtype=np.float32)
    cores = np.array(
        [
            [12, 10, 38],
            [87, 16, 110],
            [188, 55, 84],
            [249, 142, 9],
            [252, 255, 164],
        ],
        dtype=np.float32,
    )

    r = np.interp(z, paradas, cores[:, 0])
    g = np.interp(z, paradas, cores[:, 1])
    b = np.interp(z, paradas, cores[:, 2])
    rgb = np.stack((r, g, b), axis=-1)

    if mascara_alfa is not None:
        alfa = np.clip(np.asarray(mascara_alfa, dtype=np.float32), 0.0, 1.0)[..., None]
        fundo = np.array([24.0, 26.0, 32.0], dtype=np.float32)
        rgb = rgb * alfa + fundo * (1.0 - alfa)

    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")


def estimar_mapa_profundidade(
    imagem_pil: Image.Image,
    backend: str = "auto",
    mascara_alfa: np.ndarray | None = None,
    gama: float = 1.0,
    inverter: bool = False,
    lado_maximo: int = 518,
    percentis: tuple[float, float] = (2.0, 98.0),
) -> np.ndarray:
    """
    Estima o mapa de profundidade monocular de uma imagem PIL e retorna uma matriz
    NumPy 2D (`float32`) normalizada em `[0.0, 1.0]` (1.0 = mais próximo da câmera).
    """
    backend_efetivo = resolver_backend(backend)
    if backend_efetivo == "onnx":
        mapa_bruto = _inferir_profundidade_bruta_onnx(
            imagem_pil, lado_maximo=lado_maximo
        )
    else:
        mapa_bruto = _inferir_profundidade_bruta_torch(imagem_pil)

    if mascara_alfa is None and imagem_pil.mode == "RGBA":
        mascara_alfa = np.asarray(imagem_pil.getchannel("A"), dtype=np.float32) / 255.0

    return normalizar_mapa_profundidade(
        mapa_bruto,
        mascara_alfa=mascara_alfa,
        percentis=percentis,
        gama=gama,
        inverter=inverter,
    )
