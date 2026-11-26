"""Dataset fixo e reproduzível: 25 imóveis (acima do mínimo de 21 nós).

Alguns preços e uma coordenada se repetem de propósito para exercitar a
política de duplicatas descrita no README.
"""

from models import Imovel

# (id, latitude, longitude, preço, bairro, área)
_REGISTROS = [
    (1, -19.9321, -43.9402, 420000, "Savassi", 78.5),
    (2, -19.9287, -43.9351, 350000, "Savassi", 62.0),
    (3, -19.9455, -43.9503, 280000, "Lourdes", 55.0),
    (4, -19.9512, -43.9328, 610000, "Funcionários", 120.0),
    (5, -19.9184, -43.9467, 195000, "Horto", 45.0),
    (6, -19.9369, -43.9120, 330000, "Santa Tereza", 70.0),
    (7, -19.9028, -43.9284, 890000, "Buritis", 210.0),
    (8, -19.9261, -43.9374, 350000, "Savassi", 64.0),
    (9, -19.9403, -43.9219, 475000, "Funcionários", 95.0),
    (10, -19.9126, -43.9581, 240000, "Barreiro", 58.0),
    (11, -19.9578, -43.9440, 305000, "Lourdes", 66.0),
    (12, -19.9200, -43.9077, 720000, "Santa Tereza", 150.0),
    (13, -19.9338, -43.9605, 260000, "Cidade Nova", 52.0),
    (14, -19.9081, -43.9402, 385000, "Horto", 80.0),
    (15, -19.9489, -43.9183, 540000, "Funcionários", 110.0),
    (16, -19.9299, -43.9299, 350000, "Savassi", 61.5),
    (17, -19.9160, -43.9634, 175000, "Barreiro", 40.0),
    (18, -19.9431, -43.9072, 460000, "Santa Tereza", 88.0),
    (19, -19.9015, -43.9173, 990000, "Buritis", 240.0),
    (20, -19.9550, -43.9650, 220000, "Cidade Nova", 50.0),
    (21, -19.9238, -43.9510, 350000, "Lourdes", 59.0),
    (22, -19.9385, -43.9018, 680000, "Santa Efigênia", 132.0),
    (23, -19.9142, -43.9254, 295000, "Horto", 60.0),
    (24, -19.9497, -43.9359, 510000, "Lourdes", 104.0),
    (25, -19.9299, -43.9299, 410000, "Savassi", 76.0),
]


def gerar_imoveis() -> list[Imovel]:
    """Devolve uma cópia nova do dataset, para cada execução ser independente."""
    return [Imovel(*registro) for registro in _REGISTROS]


if __name__ == "__main__":
    for imovel in gerar_imoveis():
        print(imovel)
