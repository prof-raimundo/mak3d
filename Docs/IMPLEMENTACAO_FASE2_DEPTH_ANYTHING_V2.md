# Especificação e Implementação — Fase 2: Motor de Profundidade IA (`Depth Anything V2`)

## 1. Objetivo Técnico
Na Fase 1 (Nível 1), a altura `Z` da malha 3D era calculada a partir da **luminância (brilho)** da imagem. Embora funcional para logotipos e gravações, em fotografias reais de hardware isso causa distorções (ex.: uma etiqueta branca no centro de um HD preto salta para fora como uma torre, enquanto a carcaça escura afunda).

Na **Fase 2**, substituímos a luminância por **Estimativa de Profundidade Monocular por Deep Learning**, utilizando o modelo **`depth-anything/Depth-Anything-V2-Small-hf`** via Hugging Face `transformers`. O modelo compreende a geometria semântica da foto (identificando o que está em primeiro plano e o que está recuado), gerando um relevo 3D fisicamente coerente.

---

## 2. Instalação das Dependências da Fase 2
Execute no terminal PowerShell dentro de `C:\DevProjetcs\mak3d`:

```powershell
& 'C:\Users\raiwo\AppData\Local\Python\pythoncore-3.14-64\python.exe' -m pip install torch torchvision transformers accelerate
```

*(Nota: Na primeira execução, o modelo `Depth-Anything-V2-Small-hf` (~99 MB) será baixado automaticamente e armazenado em cache local para uso offline).*

---

## 3. Código do Módulo (`motor_depth_v2.py`)
Crie o arquivo `motor_depth_v2.py` na raiz do projeto (`C:\DevProjetcs\mak3d\motor_depth_v2.py`):

```python
import numpy as np
from PIL import Image
import torch
from transformers import pipeline

_DEPTH_PIPELINE = None


def obter_pipeline_depth():
    """Carrega o modelo Depth Anything V2 em singleton (CPU ou GPU CUDA se disponível)."""
    global _DEPTH_PIPELINE
    if _DEPTH_PIPELINE is None:
        dispositivo = 0 if torch.cuda.is_available() else -1
        _DEPTH_PIPELINE = pipeline(
            task="depth-estimation",
            model="depth-anything/Depth-Anything-V2-Small-hf",
            device=dispositivo,
        )
    return _DEPTH_PIPELINE


def estimar_mapa_profundidade(imagem_pil: Image.Image) -> np.ndarray:
    """
    Recebe uma imagem PIL (RGB ou RGBA) e retorna uma matriz NumPy 2D (float32)
    normalizada entre 0.0 (mais distante) e 1.0 (mais próximo da câmera).
    """
    pipe = obter_pipeline_depth()
    img_rgb = imagem_pil.convert("RGB")
    resultado = pipe(img_rgb)

    # O pipeline retorna um objeto PIL Image em 'depth'
    depth_img = resultado["depth"].resize(imagem_pil.size, Image.Resampling.LANCZOS)
    depth_arr = np.array(depth_img, dtype=np.float32)

    # Normalização Min-Max segura para [0.0, 1.0]
    d_min, d_max = float(depth_arr.min()), float(depth_arr.max())
    if d_max - d_min > 1e-6:
        depth_norm = (depth_arr - d_min) / (d_max - d_min)
    else:
        depth_norm = np.zeros_like(depth_arr)

    return depth_norm
```

---

## 4. Integração no `motor_imagem_v2.py`
Atualize a função `imagem_para_solido_relevo` no arquivo `motor_imagem_v2.py` para aceitar o parâmetro `usar_depth_ai=True`:

```python
import numpy as np
from PIL import Image
from rembg import remove
from scipy.ndimage import gaussian_filter
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial
from motor_depth_v2 import estimar_mapa_profundidade


def preparar_imagem(caminho_img, remover_fundo=True):
    img = Image.open(caminho_img).convert("RGBA")
    if remover_fundo:
        img = remove(img)
    return img


def imagem_para_solido_relevo(
    caminho_img,
    largura_cm=12.0,
    profundidade_relevo=0.45,
    espessura_base=0.25,
    resolucao=150,
    suavizacao_sigma=1.2,
    simetrico_3d=False,
    remover_fundo=True,
    usar_depth_ai=True,
):
    """Gera sólido 3D fechado usando Depth Anything V2 (IA) ou Luminância."""
    img_cor = preparar_imagem(caminho_img, remover_fundo=remover_fundo)
    w_o, h_o = img_cor.size
    alt_cm = largura_cm * (h_o / w_o)
    res_y = max(12, int(resolucao * (h_o / w_o)))

    img_resized = img_cor.resize((resolucao, res_y), Image.Resampling.LANCZOS)
    arr_rgba = np.array(img_resized, dtype=np.float32)
    alfa = arr_rgba[:, :, 3] / 255.0

    # Escolha do motor de profundidade (Fase 2 IA vs Fase 1 Luminância)
    if usar_depth_ai:
        mapa_z = estimar_mapa_profundidade(img_resized)
    else:
        mapa_z = np.array(img_resized.convert("L"), dtype=np.float32) / 255.0

    if suavizacao_sigma > 0:
        mapa_z = gaussian_filter(mapa_z, sigma=suavizacao_sigma)

    z_frente = (espessura_base / 2.0) + (mapa_z * profundidade_relevo * alfa)
    z_verso = -z_frente if simetrico_3d else np.full_like(z_frente, -(espessura_base / 2.0))

    xs = np.linspace(-largura_cm / 2, largura_cm / 2, resolucao)
    ys = np.linspace(alt_cm / 2, -alt_cm / 2, res_y)
    gx, gy = np.meshgrid(xs, ys)

    n_pts = resolucao * res_y
    vertices = np.vstack((
        np.column_stack((gx.ravel(), gy.ravel(), z_frente.ravel())),
        np.column_stack((gx.ravel(), gy.ravel(), z_verso.ravel())),
    ))

    gu, gv = np.meshgrid(np.linspace(0.0, 1.0, resolucao), np.linspace(1.0, 0.0, res_y))
    uv_grid = np.column_stack((gu.ravel(), gv.ravel()))
    uv = np.vstack((uv_grid, uv_grid))

    faces = []
    for r in range(res_y - 1):
        for c in range(resolucao - 1):
            i0 = r * resolucao + c
            i1 = i0 + 1
            i2 = (r + 1) * resolucao + c
            i3 = i2 + 1
            faces.extend(((i0, i2, i1), (i1, i2, i3)))
            b0, b1, b2, b3 = i0 + n_pts, i1 + n_pts, i2 + n_pts, i3 + n_pts
            faces.extend(((b0, b1, b2), (b1, b3, b2)))

    for c in range(resolucao - 1):
        t0, t1 = c, c + 1
        faces.extend(((t0, t1, t0 + n_pts), (t1, t1 + n_pts, t0 + n_pts)))
        bot0 = (res_y - 1) * resolucao + c
        bot1 = bot0 + 1
        faces.extend(((bot0, bot0 + n_pts, bot1), (bot1, bot0 + n_pts, bot1 + n_pts)))

    for r in range(res_y - 1):
        l0, l1 = r * resolucao, (r + 1) * resolucao
        faces.extend(((l0, l0 + n_pts, l1), (l1, l0 + n_pts, l1 + n_pts)))
        r0 = r * resolucao + (resolucao - 1)
        r1 = (r + 1) * resolucao + (resolucao - 1)
        faces.extend(((r0, r1, r0 + n_pts), (r1, r1 + n_pts, r0 + n_pts)))

    malha = trimesh.Trimesh(vertices=vertices, faces=np.array(faces), process=True)
    malha.fix_normals()
    malha.visual = TextureVisuals(
        uv=uv,
        material=PBRMaterial(
            baseColorTexture=img_resized,
            metallicFactor=0.25,
            roughnessFactor=0.45,
            alphaMode="MASK",
            alphaCutoff=0.5,
        ),
    )
    return malha
```

---

## 5. Atualização na Interface (`app_mak3d.py`)
Adicione o `gr.Checkbox(value=True, label="Usar IA de Profundidade (Depth Anything V2)")` na aba de Imagem -> 3D do `app_mak3d.py` e repasse o argumento `usar_depth_ai` para `imagem_para_solido_relevo(...)`.
