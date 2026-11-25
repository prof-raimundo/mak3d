# Diagramas de Arquitetura e Fluxo de Dados — mak3d Studio (`v2.0.0`)

Este documento reúne os diagramas técnicos atualizados do **mak3d Studio (`v2.0.0`)** em sintaxe **Mermaid**, refletindo as Fases 0 a 5 implementadas: catálogo unificado, **Depth Anything V2** multi-backend, **PBR dinâmico**, **exportação multi-formato**, **PC Builder com MountPoints** e **Reconstrução 360° (Volumétrico Local + Workers IA + Pós-Processamento)**.

---

## 1. Arquitetura Geral de Componentes (`v2.0.0`)

```mermaid
flowchart TB
    subgraph UI["Camada de Apresentação (Gradio Web UI — app_mak3d.py)"]
        A1["Aba 1: Catálogo de Hardware (12 variações)"]
        A2["Aba 2: PC Builder (Montador 3D & Vista Explodida)"]
        A3["Aba 3: Imagem 2D -> Sólido 3D (Depth AI)"]
        A4["Aba 4: Reconstrução 360° IA & Pós-Processamento"]
        A5["Visualizador WebGL (gr.Model3D) + Download (gr.File) + Preview 2D"]
    end

    subgraph HARDWARE["Catálogo Paramétrico & Montador (core/pecas)"]
        H1["Peças Individuais<br/>(HD, SSD, RAM, Cooler, GPU, MB, PSU, AIO, Gabinete)"]
        H2["PC Builder & Compatibilidade<br/>(pc_builder.py)"]
        H3["Sistema de Ancoragem<br/>(core/mount_points.py)"]
    end

    subgraph VISION["Motores de Visão & IA 360°"]
        V1["Motor Imagem -> Sólido 2.5D<br/>(motor_imagem_v2.py)"]
        V2["Motor Depth AI Multi-Backend<br/>(motor_depth_v2.py)"]
        V3["Motor Reconstrução 360°<br/>(motor_reconstrucao_360.py)"]
        V4["Pós-Processamento 360°<br/>(core/pos_processamento.py)"]
    end

    subgraph AI_MODELS["Modelos & Workers Locais"]
        M1["U2-Net (rembg / ONNX Runtime)"]
        M2["Depth Anything V2 Small (ONNX / Torch)"]
        M3["Marching Cubes 360° + Workers Isolados<br/>(TripoSR / TRELLIS / Hunyuan3D-2)"]
    end

    subgraph CORE["Núcleo Geométrico, PBR & Qualidade (core/)"]
        C1["CSG Manifold3D (csg_utils.py)"]
        C2["PBR Dinâmico & Presets (materiais.py)"]
        C3["Validador & Telemetria (validador.py)"]
        C4["Paths Seguros & Rotação (paths.py)"]
    end

    subgraph EXPORT["Exportação Multi-Formato (core/exportador.py)"]
        E1[".GLB (Preview WebGL / Padrão)"]
        E2[".STL (Impressão 3D — escala mm)"]
        E3[".GLTF (Autocontido Base64) & .OBJ"]
    end

    A1 --> H1
    A2 --> H2
    A3 --> V1
    A4 --> V3 & V4
    H2 --> H1 & H3
    H1 --> C1 & C2
    V1 <--> V2
    V3 <--> V2 & M1 & M3
    V1 <--> M1
    V2 <--> M2
    V3 --> V4
    H1 & H2 & V1 & V4 --> C3
    C3 --> E1 & E2 & E3
    C4 --> E1 & E2 & E3
    E1 & E2 & E3 --> A5
```

---

## 2. Fluxo de Dados — Pipeline Imagem 2D -> Sólido 3D (Fase 2: Depth Anything V2)

```mermaid
sequenceDiagram
    actor User as Usuário
    participant UI as Gradio UI (app_mak3d)
    participant ImgEng as motor_imagem_v2
    participant Rembg as U2-Net (rembg)
    participant DepthAI as motor_depth_v2 (ONNX/Torch)
    participant SciPy as Filtro Gaussiano
    participant Mesh as Construtor NumPy Watertight
    participant Exp as Exportador Multi-Formato

    User->>UI: Upload Imagem (.jpg/.png) + Parâmetros + Formato
    UI->>ImgEng: imagem_para_solido_relevo_com_preview()
    ImgEng->>Rembg: Isolar objeto principal (singleton)
    Rembg-->>ImgEng: Imagem RGBA com máscara alfa
    ImgEng->>DepthAI: Compor fundo cinza neutro + redimensionar múltiplo de 14
    DepthAI-->>ImgEng: Mapa de profundidade normalizado [0..1] (percentis 2%-98% no alfa)
    ImgEng->>SciPy: Aplicar gaussian_filter(sigma), gama e inversão opcional
    SciPy-->>ImgEng: Superfície suavizada + Preview RGB (Inferno)
    ImgEng->>Mesh: Construir faces frente (+Z), verso (-Z) e 4 paredes via NumPy
    ImgEng->>Mesh: Trimesh(process=False) + UV 1:1 + PBRMaterial(alphaMode=MASK)
    Mesh->>Exp: Exportar preview .GLB + formato alvo (.glb/.stl/.obj/.gltf)
    Exp-->>UI: Renderizar gr.Model3D + Preview 2D + Telemetria + Download
```

---

## 3. Fluxo de Dados — PC Builder Paramétrico & MountPoints (Fase 4)

```mermaid
flowchart LR
    B1["ConfiguracaoPC<br/>(Gabinete, MB, GPU, RAM,<br/>SSD, HD, AIO, Fans, Explosão)"] --> B2{"validar_compatibilidade_pc()"}
    B2 -->|"Incompatível"| B3["Erro claro na UI<br/>(ex: ATX em mATX / GPU)"]
    B2 -->|"Compatível + Folga GPU"| B4["Construir Gabinete<br/>+ MountPoints Raiz"]
    B4 --> B5["Ancorar Placa-Mãe<br/>+ MountPoints Relativos"]
    B5 --> B6["Acoplar RAM, SSD, GPU,<br/>AIO, PSU, HD e Coolers<br/>(matriz_base @ mat_local + explosão)"]
    B6 --> B7["Cena Única Hierárquica<br/>(trimesh.Scene + PBR)"]
    B7 --> B8["Validação Watertight<br/>+ Exportação Multi-Formato"]
```

---

## 4. Diagrama de Módulos e Dependências (`v1.6.0`)

```mermaid
classDiagram
    class app_mak3d {
        +processar_peca_catalogo(...)
        +processar_pc_builder(...)
        +processar_imagem_v2(...)
    }

    class core_materiais {
        +PRESETS_PBR dict
        +ACABAMENTOS_METAL dict
        +hex_para_rgba(cor) tuple
        +obter_materiais(preset, cor_pcb, cor_metal, cor_rgb, acabamento_metal) dict
    }

    class core_mount_points {
        +MountPoint
        +acoplar_cena(destino, peca, prefixo, matriz) list
    }

    class core_pecas_pc_builder {
        +ConfiguracaoPC
        +RelatorioCompatibilidade
        +validar_compatibilidade_pc(cfg) RelatorioCompatibilidade
        +construir_pc_completo(cfg, materiais) tuple
        +gerar_pc_completo(saida, cfg, materiais, formato) tuple
    }

    class core_exportador {
        +FORMATOS_SUPORTADOS tuple
        +exportar_modelo(obj, caminho, formato, escala_stl_mm) Path
    }

    class core_validador {
        +ResultadoValidacao
        +validar_geometria(obj) ResultadoValidacao
        +validar_glb(caminho) ResultadoValidacao
        +formatar_telemetria_markdown(res, formato) str
    }

    class motor_imagem_v2 {
        +preparar_imagem(caminho, remover_fundo) Image
        +imagem_para_silhueta_solida(...) Trimesh
        +imagem_para_solido_relevo(...) Trimesh
        +imagem_para_solido_relevo_com_preview(...) tuple
    }

    class motor_depth_v2 {
        +detectar_backends_disponiveis() dict
        +compor_rgb_neutro(img) Image
        +calcular_dimensoes_multiplo_14(w, h) tuple
        +normalizar_mapa_profundidade(mapa, mascara_alfa, ...) ndarray
        +gerar_preview_profundidade(mapa_norm) Image
        +estimar_mapa_profundidade(img, backend, ...) ndarray
    }

    app_mak3d --> core_pecas_pc_builder : monta PCs completos
    app_mak3d --> core_materiais : resolve PBR dinâmico
    app_mak3d --> core_exportador : exporta multi-formato
    app_mak3d --> core_validador : exibe telemetria
    app_mak3d --> motor_imagem_v2 : converte imagens 2D
    core_pecas_pc_builder --> core_mount_points : posiciona componentes
    core_pecas_pc_builder --> core_materiais : aplica PBR
    core_pecas_pc_builder --> core_exportador : exporta cena
    motor_imagem_v2 --> motor_depth_v2 : solicita mapa de profundidade
```
