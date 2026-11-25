from trimesh.visual.material import PBRMaterial


def obter_materiais():
    return {
        "pcb_preto": PBRMaterial(
            baseColorFactor=(0.05, 0.05, 0.07, 1.0),
            metallicFactor=0.1,
            roughnessFactor=0.4,
        ),
        "pcb_verde": PBRMaterial(
            baseColorFactor=(0.04, 0.32, 0.16, 1.0),
            metallicFactor=0.1,
            roughnessFactor=0.4,
        ),
        "ouro": PBRMaterial(
            baseColorFactor=(0.88, 0.68, 0.20, 1.0),
            metallicFactor=0.95,
            roughnessFactor=0.2,
        ),
        "aluminio": PBRMaterial(
            baseColorFactor=(0.75, 0.78, 0.80, 1.0),
            metallicFactor=0.90,
            roughnessFactor=0.28,
        ),
        "metal_escuro": PBRMaterial(
            baseColorFactor=(0.14, 0.15, 0.17, 1.0),
            metallicFactor=0.85,
            roughnessFactor=0.42,
        ),
        "cobre": PBRMaterial(
            baseColorFactor=(0.85, 0.45, 0.28, 1.0),
            metallicFactor=0.95,
            roughnessFactor=0.22,
        ),
        "plastico_fosco": PBRMaterial(
            baseColorFactor=(0.08, 0.08, 0.09, 1.0),
            metallicFactor=0.0,
            roughnessFactor=0.65,
        ),
        "rgb_ciano": PBRMaterial(
            baseColorFactor=(0.1, 0.9, 1.0, 1.0),
            emissiveFactor=(0.1, 0.85, 1.0),
            roughnessFactor=0.2,
        ),
    }
