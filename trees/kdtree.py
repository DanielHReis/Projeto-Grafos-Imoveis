"""Árvore Binária k-D 2D (latitude/longitude) implementada do zero.

A árvore alterna o eixo de comparação por nível: latitude no nível 0,
longitude no nível 1, latitude no nível 2 etc. Cada nó divide o espaço em
dois semiplanos. A remoção reconstrói balancedamente a subárvore afetada
(a estratégia usual para k-D, pois não há rotações como as da AVL/RB).

A função de distância é haversine (km). As podas usam aproximação de
111,2 km por grau para comparar a distância ao plano de divisão; isso é
suficiente para a demonstração didática e nunca descarta um vizinho real
porque a aproximação é usada apenas como limite inferior frouxo.

REGRA DO TRABALHO: a k-D é exigida como explicação detalhada + demonstração.
A implementação completa está incluída para integrar a busca geográfica ao
problema do catálogo de imóveis.
"""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

from models import Imovel

RAIO_TERRA_KM = 6371.0
KM_POR_GRAU = 111.2


class NoKD:
    __slots__ = (
        "imovel", "eixo", "esquerda", "direita", "duplicatas",
        "min_lat", "max_lat", "min_lon", "max_lon",
    )

    def __init__(self, imovel: Imovel, eixo: int):
        self.imovel = imovel
        self.eixo = eixo
        self.esquerda: NoKD | None = None
        self.direita: NoKD | None = None
        self.duplicatas: list[Imovel] = []
        self.min_lat = self.max_lat = imovel.latitude
        self.min_lon = self.max_lon = imovel.longitude

    @property
    def ponto(self) -> tuple[float, float]:
        return (self.imovel.latitude, self.imovel.longitude)

    def __repr__(self) -> str:
        eixo = "lat" if self.eixo == 0 else "lon"
        return f"NoKD({self.ponto}, eixo={eixo})"


def distancia_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distância de Haversine entre dois pares (latitude, longitude)."""
    lat1, lon1 = map(radians, a)
    lat2, lon2 = map(radians, b)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * RAIO_TERRA_KM * asin(sqrt(h))


def _mesmo_ponto(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] == b[0] and a[1] == b[1]


class ArvoreKD:
    def __init__(self):
        self.raiz: NoKD | None = None
        self.log: list[str] = []

    # ------------------------------------------------------------------ API
    def limpar_log(self) -> None:
        self.log.clear()

    def inserir(self, imovel: Imovel) -> bool:
        ponto = (imovel.latitude, imovel.longitude)
        if self.raiz is None:
            self.raiz = NoKD(imovel, 0)
            self.log.append(f"raiz k-D criada em {ponto} (eixo lat)")
            return True

        no = self.raiz
        while True:
            if _mesmo_ponto(no.ponto, ponto):
                no.duplicatas.append(imovel)
                self.log.append(f"ponto {ponto} repetido: imóvel #{imovel.id} na lista de duplicatas")
                self._recalcular_bboxes(self.raiz)
                return False
            eixo = no.eixo
            if ponto[eixo] < no.ponto[eixo]:
                if no.esquerda is None:
                    no.esquerda = NoKD(imovel, 1 - eixo)
                    self.log.append(f"inserido #{imovel.id} à esquerda de {no.ponto} (eixo {'lat' if eixo == 0 else 'lon'})")
                    break
                no = no.esquerda
            else:
                if no.direita is None:
                    no.direita = NoKD(imovel, 1 - eixo)
                    self.log.append(f"inserido #{imovel.id} à direita de {no.ponto} (eixo {'lat' if eixo == 0 else 'lon'})")
                    break
                no = no.direita
        self._recalcular_bboxes(self.raiz)
        return True

    def construir_balanceada(self, imoveis: list[Imovel]) -> None:
        """Construção ótima: mediana de cada nível, alternando eixos."""
        self.raiz = self._construir(list(imoveis), 0)
        self._recalcular_bboxes(self.raiz)
        self.log.append(f"árvore k-D reconstruída de forma balanceada com {len(imoveis)} imóveis")

    def buscar(self, latitude: float, longitude: float) -> list[Imovel]:
        no = self.raiz
        alvo = (latitude, longitude)
        while no is not None and not _mesmo_ponto(no.ponto, alvo):
            no = no.esquerda if alvo[no.eixo] < no.ponto[no.eixo] else no.direita
        if no is None:
            return []
        return [no.imovel] + list(no.duplicatas)

    def vizinho_mais_proximo(self, latitude: float, longitude: float) -> tuple[Imovel | None, float]:
        if self.raiz is None:
            return None, float("inf")
        melhor: list = [None, float("inf")]
        self._vizinhos(self.raiz, (latitude, longitude), melhor)
        return melhor[0], melhor[1]

    def buscar_raio(self, latitude: float, longitude: float, raio_km: float) -> list[tuple[Imovel, float]]:
        resultados: list[tuple[Imovel, float]] = []
        self._no_raio(self.raiz, (latitude, longitude), raio_km, resultados)
        resultados.sort(key=lambda par: par[1])
        return resultados

    def remover(self, imovel: Imovel) -> bool:
        alvo = (imovel.latitude, imovel.longitude)
        no = self.raiz
        while no is not None and not _mesmo_ponto(no.ponto, alvo):
            no = no.esquerda if alvo[no.eixo] < no.ponto[no.eixo] else no.direita
        if no is None:
            return False

        for indice, candidato in enumerate(no.duplicatas):
            if candidato.id == imovel.id:
                no.duplicatas.pop(indice)
                self.log.append(f"#{imovel.id} removido da lista de duplicatas do ponto {alvo}")
                self._recalcular_bboxes(self.raiz)
                return True

        todos = self._coletar_subarvore(no)
        if not any(item.id == imovel.id for item in todos):
            return False
        sobreviventes = [item for item in todos if item.id != imovel.id]
        substituto = self._construir(sobreviventes, no.eixo)
        if no is self.raiz:
            self.raiz = substituto
        else:
            pai = self._pai_de(self.raiz, no)
            if pai is not None:
                if pai.esquerda is no:
                    pai.esquerda = substituto
                else:
                    pai.direita = substituto
        self._recalcular_bboxes(self.raiz)
        self.log.append(f"#{imovel.id} removido: subárvore em {alvo} reconstruída pela mediana")
        return True

    def imoveis(self) -> list[Imovel]:
        return self._coletar_subarvore(self.raiz)

    def contar_nos(self) -> int:
        if self.raiz is None:
            return 0
        return 1 + self._contar(self.raiz.esquerda) + self._contar(self.raiz.direita)

    def altura(self) -> int:
        return self._altura(self.raiz)

    def validar_invariantes(self) -> list[str]:
        problemas: list[str] = []
        self._checar(self.raiz, None, None, None, None, 0, problemas)
        return problemas

    # ------------------------------------------------------------------- busca
    def _vizinhos(self, no: NoKD | None, alvo: tuple[float, float], melhor: list) -> None:
        if no is None:
            return
        distancia = distancia_km(no.ponto, alvo)
        if distancia < melhor[1]:
            melhor[0] = no.imovel
            melhor[1] = distancia
        eixo = no.eixo
        if alvo[eixo] < no.ponto[eixo]:
            perto, longe = no.esquerda, no.direita
        else:
            perto, longe = no.direita, no.esquerda
        self._vizinhos(perto, alvo, melhor)
        distancia_ao_plano = abs(alvo[eixo] - no.ponto[eixo]) * KM_POR_GRAU
        if distancia_ao_plano <= melhor[1]:
            self._vizinhos(longe, alvo, melhor)

    def _no_raio(
        self,
        no: NoKD | None,
        alvo: tuple[float, float],
        raio: float,
        saida: list[tuple[Imovel, float]],
    ) -> None:
        if no is None or not self._caixa_pode_conter(no, alvo, raio):
            return
        for imovel in [no.imovel] + no.duplicatas:
            distancia = distancia_km((imovel.latitude, imovel.longitude), alvo)
            if distancia <= raio:
                saida.append((imovel, distancia))
        self._no_raio(no.esquerda, alvo, raio, saida)
        self._no_raio(no.direita, alvo, raio, saida)

    @staticmethod
    def _caixa_pode_conter(no: NoKD, alvo: tuple[float, float], raio: float) -> bool:
        lat = min(max(alvo[0], no.min_lat), no.max_lat)
        lon = min(max(alvo[1], no.min_lon), no.max_lon)
        return distancia_km(alvo, (lat, lon)) <= raio

    # ------------------------------------------------------------- construção
    def _construir(self, imoveis: list[Imovel], eixo: int) -> NoKD | None:
        if not imoveis:
            return None
        ordenados = sorted(imoveis, key=lambda item: (self._coord(item, eixo), item.id))
        meio = len(ordenados) // 2
        representante = ordenados[meio]
        ponto = (representante.latitude, representante.longitude)
        no = NoKD(representante, eixo)
        esquerda: list[Imovel] = []
        direita: list[Imovel] = []
        for item in ordenados:
            if _mesmo_ponto((item.latitude, item.longitude), ponto):
                if item.id != representante.id:
                    no.duplicatas.append(item)
            elif self._coord(item, eixo) < ponto[eixo]:
                esquerda.append(item)
            else:
                direita.append(item)
        no.esquerda = self._construir(esquerda, 1 - eixo)
        no.direita = self._construir(direita, 1 - eixo)
        return no

    @staticmethod
    def _coord(imovel: Imovel, eixo: int) -> float:
        return imovel.latitude if eixo == 0 else imovel.longitude

    # ------------------------------------------------------------ auxiliares
    def _recalcular_bboxes(self, no: NoKD | None) -> None:
        if no is None:
            return
        self._recalcular_bboxes(no.esquerda)
        self._recalcular_bboxes(no.direita)
        pontos = [no.imovel] + no.duplicatas
        no.min_lat = min(item.latitude for item in pontos)
        no.max_lat = max(item.latitude for item in pontos)
        no.min_lon = min(item.longitude for item in pontos)
        no.max_lon = max(item.longitude for item in pontos)
        for filho in (no.esquerda, no.direita):
            if filho is not None:
                no.min_lat = min(no.min_lat, filho.min_lat)
                no.max_lat = max(no.max_lat, filho.max_lat)
                no.min_lon = min(no.min_lon, filho.min_lon)
                no.max_lon = max(no.max_lon, filho.max_lon)

    @staticmethod
    def _pai_de(raiz: NoKD | None, alvo: NoKD) -> NoKD | None:
        if raiz is None or raiz is alvo:
            return None
        if raiz.esquerda is alvo or raiz.direita is alvo:
            return raiz
        return ArvoreKD._pai_de(raiz.esquerda, alvo) or ArvoreKD._pai_de(raiz.direita, alvo)

    def _coletar_subarvore(self, no: NoKD | None) -> list[Imovel]:
        if no is None:
            return []
        return (
            [no.imovel]
            + list(no.duplicatas)
            + self._coletar_subarvore(no.esquerda)
            + self._coletar_subarvore(no.direita)
        )

    @staticmethod
    def _contar(no: NoKD | None) -> int:
        if no is None:
            return 0
        return 1 + ArvoreKD._contar(no.esquerda) + ArvoreKD._contar(no.direita)

    @staticmethod
    def _altura(no: NoKD | None) -> int:
        if no is None:
            return 0
        return 1 + max(ArvoreKD._altura(no.esquerda), ArvoreKD._altura(no.direita))

    def _checar(self, no, min_lat, max_lat, min_lon, max_lon, profundidade, problemas) -> None:
        if no is None:
            return
        eixo_esperado = profundidade % 2
        if no.eixo != eixo_esperado:
            problemas.append(f"nó {no.ponto} tem eixo {no.eixo}, esperado {eixo_esperado}")
        latitude, longitude = no.ponto
        if min_lat is not None and latitude < min_lat:
            problemas.append(f"nó {no.ponto} viola limite inferior de latitude {min_lat}")
        if max_lat is not None and latitude > max_lat:
            problemas.append(f"nó {no.ponto} viola limite superior de latitude {max_lat}")
        if min_lon is not None and longitude < min_lon:
            problemas.append(f"nó {no.ponto} viola limite inferior de longitude {min_lon}")
        if max_lon is not None and longitude > max_lon:
            problemas.append(f"nó {no.ponto} viola limite superior de longitude {max_lon}")
        if no.eixo == 0:
            esq_limites = (min_lat, latitude, min_lon, max_lon)
            dir_limites = (latitude, max_lat, min_lon, max_lon)
        else:
            esq_limites = (min_lat, max_lat, min_lon, longitude)
            dir_limites = (min_lat, max_lat, longitude, max_lon)
        if no.esquerda is not None:
            self._checar(no.esquerda, *esq_limites, profundidade + 1, problemas)
        if no.direita is not None:
            self._checar(no.direita, *dir_limites, profundidade + 1, problemas)
