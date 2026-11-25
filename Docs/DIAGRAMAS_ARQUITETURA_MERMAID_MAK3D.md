# Diagramas de Arquitetura e Fluxo de Dados — mak3d Studio (v2.0)

Este documento reúne os diagramas técnicos atualizados do **mak3d Studio** em sintaxe **Mermaid**, incluindo a evolução da **Fase 2 (Depth Anything V2)** para estimativa de profundidade monocular por Inteligência Artificial.

---

## 1. Arquitetura Geral de Componentes (v2.0)

```mermaid
flowchart TB
    subgraph UI["Camada de Apresentação (Gradio Web UI)"]
        A1["Aba 1: Catálogo de Hardware"]
        A2["Aba 2: Imagem 2D -> Sólido 3D (Nível 1 & 2)"]
        A3["Visualizador Interativo WebGL (gr.Model3D)"]
    end

    subgraph ORCH["Camada de Orquestração (app_mak3d.py)"]
        B1["processar_peca_catalogo()"]
        B2["processar_imagem_v2()"]
    end

    subgraph ENGINES["Motores de Geração"]
        C1["Gerador Paramétrico & CSG (catalogo_3d.py)"]
        C2["Motor Imagem -> Sólido (motor_imagem_v2.py)"]
        C3["Motor Depth AI (motor_depth_v2.py)"]
    end

    subgraph AI_MODELS["Modelos de IA Locais (Offline)"]
        M1["U2-Net (rembg / ONNX)"]
        M2["Depth Anything V2 Small (Transformers / PyTorch)"]
    end

    subgraph GEOM["Núcleo Geométrico & Renderização"]
        D1["Trimesh (Malhas, Cenas, Texturas UV)"]
        D2["Manifold3D (Operações Booleanas CSG)"]
        D3["PBRMaterial (Metalicidade, Rugosidade, Emissão)"]
    end

    subgraph OUT["Exportação"]
        E1["Arquivo Binário .GLB (glTF 2.0)"]
    end

    A1 --> B1
    A2 --> B2
    B1 --> C1
    B2 --> C2
    C2 <--> C3
    C2 <--> M1
    C3 <--> M2
    C1 --> D1 & D2 & D3
    C2 --> D1 & D3
    D1 & D2 & D3 --> E1
    E1 --> A3
```

---

## 2. Fluxo de Dados — Pipeline Imagem 2D -> Sólido 3D (Fase 2: Depth Anything V2)

```mermaid
sequenceDiagram
    actor User as Usuário
    participant UI as Gradio UI
    participant Rembg as IA Segmentação (U2-Net)
    participant DepthAI as Depth Anything V2
    participant SciPy as Filtro Gaussiano
    participant Mesh as Construtor Watertight (Trimesh)
    participant GLB as Exportador .GLB

    User->>UI: Upload Imagem (.jpg/.png) + Modo Depth AI
    UI->>Rembg: Isolar objeto principal
    Rembg-->>UI: Imagem RGBA com fundo transparente (Máscara Alfa)
    UI->>DepthAI: Estimar mapa de profundidade monocular
    DepthAI-->>UI: Matriz normalizada [0.0 .. 1.0] (Profundidade Real)
    UI->>SciPy: Aplicar gaussian_filter(sigma)
    SciPy-->>UI: Superfície suavizada sem ruídos
    UI->>Mesh: Calcular Vértices Frontais (+Z) e Traseiros (-Z)
    UI->>Mesh: Mapear Coordenadas UV + PBRMaterial
    UI->>Mesh: Costurar faces frontais, traseiras e 4 paredes laterais
    Mesh->>GLB: Exportar malha fechada (.glb)
    GLB-->>UI: Renderizar no gr.Model3D e liberar download
```

---

## 3. Fluxo de Dados — Catálogo Paramétrico & Escavação CSG

```mermaid
flowchart LR
    P1["Parâmetros da Peça<br/>(Dimensões, Nº Fans, RGB)"] --> P2["Primitivas Base<br/>(Box, Cylinder)"]
    P2 --> P3{"Operações Booleanas<br/>(Manifold3D)"}
    P3 -->|"difference()"| P4["Furos de Parafusos,<br/>Cavidades de Fans &<br/>Entalhes M.2/PCIe"]
    P4 --> P5["Atribuição PBR<br/>(Ouro, Cobre, PCB, Alumínio)"]
    P5 --> P6["Montagem da Cena<br/>(trimesh.Scene)"]
    P6 --> P7["Exportação .GLB"]
```

---

## 4. Diagrama de Módulos e Dependências

```mermaid
classDiagram
    class app_mak3d {
        +gerar_hd_35(saida)
        +processar_peca_catalogo(tipo_peca, num_fans_gpu)
        +processar_imagem_v2(imagem_path, modo, usar_depth_ai, ...)
    }

    class catalogo_3d {
        +obter_materiais() dict
        +furar_malha(malha, raio, altura, pos) Trimesh
        +cortar_caixa(malha, dims, pos) Trimesh
        +gerar_ssd_nvme(saida)
        +gerar_memoria_ram(saida)
        +gerar_gpu(saida, num_fans)
    }

    class motor_imagem_v2 {
        +preparar_imagem(caminho_img, remover_fundo) Image
        +imagem_para_silhueta_solida(caminho_img, ...) Trimesh
        +imagem_para_solido_relevo(caminho_img, usar_depth_ai, ...) Trimesh
    }

    class motor_depth_v2 {
        -pipeline_depth
        +carregar_modelo_depth()
        +estimar_mapa_profundidade(imagem_pil) ndarray
    }

    app_mak3d --> catalogo_3d : importa geradores
    app_mak3d --> motor_imagem_v2 : importa conversores
    motor_imagem_v2 --> motor_depth_v2 : solicita mapa Z (Fase 2)
```
