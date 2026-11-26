"""Árvore 2-3-4 (B-Tree de ordem 4) implementada do zero.

Cada nó guarda 1, 2 ou 3 chaves ordenadas; um nó com k chaves tem k+1 filhos.
Todas as folhas ficam na mesma profundidade porque:
  * na inserção, um nó com 3 chaves é dividido ANTES da descida (top-down);
  * na exclusão, o filho visitado é garantido com pelo menos 2 chaves
    (empréstimo ou fusão com um irmão) ANTES da descida.

Chave: ``preço`` do imóvel. Imóveis com o mesmo preço são todos mantidos na
lista ``duplicatas`` do nó; a chave só é removida da árvore quando essa lista
esvazia. Assim os invariantes da 2-3-4 nunca são violados por repetições.
"""

from __future__ import annotations

from bisect import bisect_left

from models import Imovel


class No234:
    __slots__ = ("chaves", "filhos", "folha", "duplicatas", "pai")

    def __init__(self, chaves, folha=True, filhos=None, duplicatas=None):
        self.chaves = list(chaves)
        self.folha = folha
        self.filhos = list(filhos or [])
        self.duplicatas = (
            {chave: list(valores) for chave, valores in duplicatas.items()}
            if duplicatas
            else {chave: [] for chave in self.chaves}
        )
        self.pai = None
        for filho in self.filhos:
            filho.pai = self

    def __repr__(self) -> str:
        return f"No234({self.chaves})"


class Arvore234:
    def __init__(self):
        self.raiz: No234 | None = None
        self.log: list[str] = []

    # ------------------------------------------------------------------ API
    def limpar_log(self) -> None:
        self.log.clear()

    def inserir(self, imovel: Imovel) -> bool:
        """Insere por preço. Retorna False quando apenas acrescenta duplicata."""
        chave = imovel.preco
        if self.raiz is None:
            self.raiz = No234([chave])
            self.raiz.duplicatas[chave].append(imovel)
            self.log.append(f"criada raiz com chave {chave:.0f}")
            return True

        no = self.raiz
        while True:
            if len(no.chaves) == 3:
                no = self._dividir(no, no.pai)
            indice = bisect_left(no.chaves, chave)
            if indice < len(no.chaves) and no.chaves[indice] == chave:
                no.duplicatas[chave].append(imovel)
                self.log.append(f"chave {chave:.0f} repetida: duplicata armazenada no nó {no.chaves}")
                return False
            if no.folha:
                no.chaves.insert(indice, chave)
                no.duplicatas[chave] = [imovel]
                self.log.append(f"chave {chave:.0f} inserida na folha {no.chaves}")
                return True
            no = no.filhos[indice]

    def buscar(self, chave: float) -> list[Imovel]:
        no = self._no_da_chave(chave)
        return list(no.duplicatas.get(chave, [])) if no else []

    def buscar_faixa(self, minimo: float, maximo: float) -> list[Imovel]:
        """Todos os imóveis com minimo <= preço <= maximo, em ordem de preço."""
        resultado: list[Imovel] = []
        self._visitar_faixa(self.raiz, minimo, maximo, resultado)
        return resultado

    def remover(self, chave: float) -> bool:
        """Remove a chave e todas as duplicatas associadas a ela."""
        if self.raiz is None:
            return False
        removido = self._excluir_rec(self.raiz, chave)
        if removido:
            self.log.append(f"chave {chave:.0f} removida da 2-3-4")
            if len(self.raiz.chaves) == 0:
                self.raiz = self.raiz.filhos[0] if self.raiz.filhos else None
                if self.raiz is not None:
                    self.raiz.pai = None
                self.log.append("raiz vazia: altura da árvore reduzida em 1")
        return removido

    def remover_imovel(self, imovel: Imovel) -> bool:
        """Remove um imóvel específico da chave de preço; usa a exclusão acima
        apenas quando a lista de duplicatas esvazia."""
        no = self._no_da_chave(imovel.preco)
        if no is None:
            return False
        duplicatas = no.duplicatas.get(imovel.preco, [])
        for indice, candidato in enumerate(duplicatas):
            if candidato.id == imovel.id:
                duplicatas.pop(indice)
                self.log.append(f"imóvel #{imovel.id} removido da lista de duplicatas {imovel.preco:.0f}")
                if not duplicatas:
                    self.remover(imovel.preco)
                return True
        return False

    def imoveis(self) -> list[Imovel]:
        resultado: list[Imovel] = []
        self._coletar(self.raiz, resultado)
        return resultado

    def contar_nos(self) -> int:
        return self._contar(self.raiz)

    def altura(self) -> int:
        no = self.raiz
        altura = 0
        while no is not None:
            altura += 1
            no = no.filhos[0] if no.filhos else None
        return altura

    def validar_invariantes(self) -> list[str]:
        problemas: list[str] = []
        if self.raiz is None:
            return problemas
        if self.raiz.pai is not None:
            problemas.append("A raiz possui pai")
        profundidades: set[int] = set()
        self._checar(self.raiz, None, None, 0, profundidades, problemas)
        if len(profundidades) > 1:
            problemas.append(f"Folhas em profundidades diferentes: {sorted(profundidades)}")
        return problemas

    # -------------------------------------------------------------- divisão
    def _dividir(self, no: No234, pai: No234 | None) -> No234:
        """Divide um nó com 3 chaves, empurrando a mediana para o pai."""
        meia = no.chaves[1]
        direita = No234([no.chaves[2]], folha=no.folha)
        direita.duplicatas[no.chaves[2]] = no.duplicatas.get(no.chaves[2], [])
        if not no.folha:
            direita.filhos = no.filhos[2:]
            for filho in direita.filhos:
                filho.pai = direita
        duplicatas_meia = no.duplicatas.get(meia, [])

        no.chaves = [no.chaves[0]]
        no.duplicatas = {no.chaves[0]: no.duplicatas.get(no.chaves[0], [])}
        if not no.folha:
            no.filhos = no.filhos[:2]

        self.log.append(f"split: nó {[no.chaves[0], meia, direita.chaves[0]]} → mediana {meia:.0f} sobe")

        if pai is None:
            self.raiz = No234(
                [meia],
                folha=False,
                filhos=[no, direita],
                duplicatas={meia: duplicatas_meia},
            )
            return self.raiz

        indice = pai.filhos.index(no)
        pai.chaves.insert(indice, meia)
        pai.filhos.insert(indice + 1, direita)
        direita.pai = pai
        pai.duplicatas[meia] = duplicatas_meia
        return pai

    # -------------------------------------------------------------- exclusão
    def _garantir(self, no: No234, indice: int) -> None:
        """Garante que o filho ``indice`` tenha ao menos 2 chaves antes da descida."""
        filho = no.filhos[indice]
        if len(filho.chaves) >= 2:
            return

        if indice > 0 and len(no.filhos[indice - 1].chaves) >= 2:
            irmao = no.filhos[indice - 1]
            chave_pai = no.chaves[indice - 1]
            chave_irmao = irmao.chaves.pop()
            filho.chaves.insert(0, chave_pai)
            no.chaves[indice - 1] = chave_irmao
            filho.duplicatas[chave_pai] = no.duplicatas.pop(chave_pai, [])
            no.duplicatas[chave_irmao] = irmao.duplicatas.pop(chave_irmao, [])
            if not irmao.folha:
                filho.filhos.insert(0, irmao.filhos.pop())
                filho.filhos[0].pai = filho
            self.log.append(f"empréstimo à esquerda: {chave_pai:.0f} desce, {chave_irmao:.0f} sobe")
            return

        if indice + 1 < len(no.filhos) and len(no.filhos[indice + 1].chaves) >= 2:
            irmao = no.filhos[indice + 1]
            chave_pai = no.chaves[indice]
            chave_irmao = irmao.chaves.pop(0)
            filho.chaves.append(chave_pai)
            no.chaves[indice] = chave_irmao
            filho.duplicatas[chave_pai] = no.duplicatas.pop(chave_pai, [])
            no.duplicatas[chave_irmao] = irmao.duplicatas.pop(chave_irmao, [])
            if not irmao.folha:
                filho.filhos.append(irmao.filhos.pop(0))
                filho.filhos[-1].pai = filho
            self.log.append(f"empréstimo à direita: {chave_pai:.0f} desce, {chave_irmao:.0f} sobe")
            return

        if indice + 1 < len(no.filhos):
            irmao = no.filhos[indice + 1]
            chave_pai = no.chaves.pop(indice)
            no.filhos.pop(indice + 1)
            filho.chaves.append(chave_pai)
            filho.duplicatas[chave_pai] = no.duplicatas.pop(chave_pai, [])
            self._fundir_chaves(filho, irmao)
            self.log.append(f"fusão: filho esquerdo + irmão direito + mediana {chave_pai:.0f}")
        else:
            irmao = no.filhos[indice - 1]
            chave_pai = no.chaves.pop(indice - 1)
            no.filhos.pop(indice)
            irmao.chaves.append(chave_pai)
            irmao.duplicatas[chave_pai] = no.duplicatas.pop(chave_pai, [])
            self._fundir_chaves(irmao, filho)
            self.log.append(f"fusão: filho direito + irmão esquerdo + mediana {chave_pai:.0f}")

    @staticmethod
    def _fundir_chaves(destino: No234, origem: No234) -> None:
        for chave in origem.chaves:
            destino.duplicatas.setdefault(chave, []).extend(origem.duplicatas.get(chave, []))
        destino.chaves.extend(origem.chaves)
        if not origem.folha:
            for filho in origem.filhos:
                filho.pai = destino
                destino.filhos.append(filho)

    def _excluir_rec(self, no: No234, chave: float) -> bool:
        indice = bisect_left(no.chaves, chave)

        if indice < len(no.chaves) and no.chaves[indice] == chave:
            if no.folha:
                no.chaves.pop(indice)
                no.duplicatas.pop(chave, None)
                return True
            self._garantir(no, indice)
            indice = bisect_left(no.chaves, chave)
            if indice >= len(no.chaves) or no.chaves[indice] != chave:
                return self._excluir_rec(no, chave)
            predecessor = self._maior_chave(no.filhos[indice])
            copia_duplicatas = list(no.filhos[indice].duplicatas.get(predecessor, []))
            no.duplicatas.pop(chave, None)
            no.chaves[indice] = predecessor
            no.duplicatas[predecessor] = copia_duplicatas
            self.log.append(f"chave interna {chave:.0f} substituída pelo predecessor {predecessor:.0f}")
            return self._excluir_rec(no.filhos[indice], predecessor)

        if no.folha:
            return False
        self._garantir(no, indice)
        indice = bisect_left(no.chaves, chave)
        if indice < len(no.chaves) and no.chaves[indice] == chave:
            return self._excluir_rec(no, chave)
        return self._excluir_rec(no.filhos[indice], chave)

    # -------------------------------------------------------------- auxiliares
    def _no_da_chave(self, chave: float) -> No234 | None:
        no = self.raiz
        while no is not None:
            indice = bisect_left(no.chaves, chave)
            if indice < len(no.chaves) and no.chaves[indice] == chave:
                return no
            if no.folha:
                return None
            no = no.filhos[indice]
        return None

    def _maior_chave(self, no: No234) -> float:
        while not no.folha:
            no = no.filhos[-1]
        return no.chaves[-1]

    def _visitar_faixa(self, no: No234 | None, minimo: float, maximo: float, saida: list[Imovel]) -> None:
        if no is None or minimo > maximo:
            return
        for indice, chave in enumerate(no.chaves):
            if not no.folha and minimo < chave:
                self._visitar_faixa(no.filhos[indice], minimo, min(maximo, chave), saida)
            if minimo <= chave <= maximo:
                saida.extend(no.duplicatas.get(chave, []))
        if not no.folha and no.chaves[-1] <= maximo:
            self._visitar_faixa(no.filhos[-1], max(minimo, no.chaves[-1]), maximo, saida)

    def _coletar(self, no: No234 | None, saida: list[Imovel]) -> None:
        if no is None:
            return
        for indice, chave in enumerate(no.chaves):
            if not no.folha:
                self._coletar(no.filhos[indice], saida)
            saida.extend(no.duplicatas.get(chave, []))
        if not no.folha:
            self._coletar(no.filhos[-1], saida)

    def _contar(self, no: No234 | None) -> int:
        if no is None:
            return 0
        return 1 + sum(self._contar(filho) for filho in no.filhos)

    def _checar(self, no, minimo, maximo, profundidade, profundidades, problemas) -> None:
        if no is None:
            return
        if not 1 <= len(no.chaves) <= 3:
            problemas.append(f"nó {no.chaves} tem {len(no.chaves)} chaves (esperado 1 a 3)")
        if no.chaves != sorted(no.chaves) or len(set(no.chaves)) != len(no.chaves):
            problemas.append(f"nó {no.chaves} não está ordenado/sem repetições")
        if no.folha and no.filhos:
            problemas.append(f"folha {no.chaves} possui filhos")
        if not no.folha and len(no.filhos) != len(no.chaves) + 1:
            problemas.append(f"nó {no.chaves} tem {len(no.filhos)} filhos (esperado {len(no.chaves) + 1})")
        for chave in no.chaves:
            if minimo is not None and chave <= minimo:
                problemas.append(f"chave {chave} viola limite inferior {minimo}")
            if maximo is not None and chave >= maximo:
                problemas.append(f"chave {chave} viola limite superior {maximo}")
            if chave not in no.duplicatas:
                problemas.append(f"chave {chave} sem lista de duplicatas no nó {no.chaves}")
        for chave in no.duplicatas:
            if chave not in no.chaves:
                problemas.append(f"duplicatas órfãs da chave {chave} no nó {no.chaves}")
        if no.folha:
            profundidades.add(profundidade)
        for indice, filho in enumerate(no.filhos):
            if filho.pai is not no:
                problemas.append(f"pai incorreto do filho {indice} do nó {no.chaves}")
            limite_inferior = no.chaves[indice - 1] if indice > 0 else minimo
            limite_superior = no.chaves[indice] if indice < len(no.chaves) else maximo
            self._checar(filho, limite_inferior, limite_superior, profundidade + 1, profundidades, problemas)
