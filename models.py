"""Modelo de dados do catálogo de imóveis usado pelas três estruturas.

A classe é deliberadamente simples: ela não conhece nenhuma árvore e apenas
representa o registro que será indexado pelas chaves id, preço e coordenada.
"""

from dataclasses import dataclass


@dataclass
class Imovel:
    id: int
    latitude: float
    longitude: float
    preco: float
    bairro: str
    area: float

    def __str__(self) -> str:
        return (
            f"#{self.id:02d} | {self.bairro:<12} | R$ {self.preco:>10,.0f} | "
            f"{self.area:>6.1f} m² | ({self.latitude:.4f}, {self.longitude:.4f})"
        )
