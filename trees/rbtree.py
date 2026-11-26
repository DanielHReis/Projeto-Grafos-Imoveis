"""Árvore Binária Rubro-Negra implementada do zero.

Segue o algoritmo clássico de CLRS com um nó sentinela (``nil``) preto.
O sentinela evita casos especiais com ``None`` durante a correção após
exclusão: todo nó tem dois filhos e um pai, mesmo que seja o ``nil``.

Chave: ``id`` do imóvel (única). Inserir um id existente atualiza o registro
(upsert) e incrementa o contador ``atualizacoes`` do nó; nenhum nó novo é criado.
"""

from __future__ import annotations

from models import Imovel

VERMELHO = "V"
PRETO = "P"


class NoRubroNegro:
    __slots__ = ("chave", "valor", "cor", "esquerda", "direita", "pai", "atualizacoes")

    def __init__(self, chave=None, valor=None, cor=VERMELHO):
        self.chave = chave
        self.valor = valor
        self.cor = cor
        self.esquerda = None
        self.direita = None
        self.pai = None
        self.atualizacoes = 0

    def __repr__(self) -> str:
        cor = "preto" if self.cor == PRETO else "vermelho"
        return f"NoRB({self.chave}, {cor})"


class ArvoreRubroNegra:
    def __init__(self):
        self.nil = NoRubroNegro(cor=PRETO)
        self.nil.esquerda = self.nil
        self.nil.direita = self.nil
        self.nil.pai = self.nil
        self.raiz = self.nil
        self.log: list[str] = []

    # ------------------------------------------------------------------ API
    def limpar_log(self) -> None:
        self.log.clear()

    def inserir(self, imovel: Imovel) -> bool:
        """Insere o imóvel pela chave id. Retorna False se foi apenas upsert."""
        no = self.raiz
        pai = self.nil
        while no is not self.nil:
            pai = no
            if imovel.id < no.chave:
                no = no.esquerda
            elif imovel.id > no.chave:
                no = no.direita
            else:
                no.valor = imovel
                no.atualizacoes += 1
                self.log.append(f"id {imovel.id} já existe: atualização (upsert) no mesmo nó")
                return False

        z = NoRubroNegro(imovel.id, imovel, VERMELHO)
        z.esquerda = self.nil
        z.direita = self.nil
        z.pai = pai
        if pai is self.nil:
            self.raiz = z
        elif z.chave < pai.chave:
            pai.esquerda = z
        else:
            pai.direita = z
        self.log.append(f"inserido id {imovel.id} como nó vermelho")
        self._corrigir_insercao(z)
        return True

    def buscar(self, chave: int) -> Imovel | None:
        no = self.raiz
        while no is not self.nil:
            if chave < no.chave:
                no = no.esquerda
            elif chave > no.chave:
                no = no.direita
            else:
                return no.valor
        return None

    def remover(self, chave: int) -> bool:
        z = self.raiz
        while z is not self.nil and z.chave != chave:
            z = z.esquerda if chave < z.chave else z.direita
        if z is self.nil:
            return False
        self._remover_no(z)
        self.log.append(f"removido id {chave} + correção pós-exclusão")
        return True

    def em_ordem(self) -> list[Imovel]:
        resultado: list[Imovel] = []
        self._em_ordem(self.raiz, resultado)
        return resultado

    def contar_nos(self) -> int:
        return self._contar(self.raiz)

    def altura(self) -> int:
        """Altura em número de nós (raiz = 1; árvore vazia = 0)."""
        return self._altura(self.raiz)

    def validar_invariantes(self) -> list[str]:
        """Devolve uma lista de problemas; vazia significa árvore válida."""
        problemas: list[str] = []
        if self.raiz is not self.nil and self.raiz.cor != PRETO:
            problemas.append("A raiz não é preta")
        if self.nil.cor != PRETO:
            problemas.append("O sentinela nil não é preto")
        if self._checar(self.raiz, None, None, problemas) is None:
            problemas.append("Não foi possível verificar todas as alturas-negras")
        return problemas

    # ------------------------------------------------------------- rotações
    def _rotacionar_esquerda(self, x: NoRubroNegro) -> None:
        y = x.direita
        x.direita = y.esquerda
        if y.esquerda is not self.nil:
            y.esquerda.pai = x
        y.pai = x.pai
        if x.pai is self.nil:
            self.raiz = y
        elif x is x.pai.esquerda:
            x.pai.esquerda = y
        else:
            x.pai.direita = y
        y.esquerda = x
        x.pai = y
        self.log.append(f"rotação à esquerda no id {x.chave}")

    def _rotacionar_direita(self, x: NoRubroNegro) -> None:
        y = x.esquerda
        x.esquerda = y.direita
        if y.direita is not self.nil:
            y.direita.pai = x
        y.pai = x.pai
        if x.pai is self.nil:
            self.raiz = y
        elif x is x.pai.direita:
            x.pai.direita = y
        else:
            x.pai.esquerda = y
        y.direita = x
        x.pai = y
        self.log.append(f"rotação à direita no id {x.chave}")

    # ------------------------------------------------------- correção insert
    def _corrigir_insercao(self, z: NoRubroNegro) -> None:
        while z.pai.cor == VERMELHO:
            avo = z.pai.pai
            if z.pai is avo.esquerda:
                tio = avo.direita
                if tio.cor == VERMELHO:
                    z.pai.cor = PRETO
                    tio.cor = PRETO
                    avo.cor = VERMELHO
                    self.log.append(f"recolorimento: id {z.pai.chave} e tio {tio.chave} → pretos; avô {avo.chave} → vermelho")
                    z = avo
                else:
                    if z is z.pai.direita:
                        z = z.pai
                        self._rotacionar_esquerda(z)
                    z.pai.cor = PRETO
                    z.pai.pai.cor = VERMELHO
                    self.log.append(f"recolorimento: pai {z.pai.chave} → preto; avô {z.pai.pai.chave} → vermelho")
                    self._rotacionar_direita(z.pai.pai)
            else:
                tio = avo.esquerda
                if tio.cor == VERMELHO:
                    z.pai.cor = PRETO
                    tio.cor = PRETO
                    avo.cor = VERMELHO
                    self.log.append(f"recolorimento: id {z.pai.chave} e tio {tio.chave} → pretos; avô {avo.chave} → vermelho")
                    z = avo
                else:
                    if z is z.pai.esquerda:
                        z = z.pai
                        self._rotacionar_direita(z)
                    z.pai.cor = PRETO
                    z.pai.pai.cor = VERMELHO
                    self.log.append(f"recolorimento: pai {z.pai.chave} → preto; avô {z.pai.pai.chave} → vermelho")
                    self._rotacionar_esquerda(z.pai.pai)
        if self.raiz.cor != PRETO:
            self.raiz.cor = PRETO
            self.log.append("raiz forçada para preto")

    # ------------------------------------------------------- correção delete
    def _transplantar(self, u: NoRubroNegro, v: NoRubroNegro) -> None:
        if u.pai is self.nil:
            self.raiz = v
        elif u is u.pai.esquerda:
            u.pai.esquerda = v
        else:
            u.pai.direita = v
        v.pai = u.pai

    def _remover_no(self, z: NoRubroNegro) -> None:
        y = z
        cor_removida = y.cor
        if z.esquerda is self.nil:
            x = z.direita
            self._transplantar(z, z.direita)
        elif z.direita is self.nil:
            x = z.esquerda
            self._transplantar(z, z.esquerda)
        else:
            y = self._minimo(z.direita)
            cor_removida = y.cor
            x = y.direita
            if y.pai is z:
                x.pai = y
            else:
                self._transplantar(y, y.direita)
                y.direita = z.direita
                y.direita.pai = y
            self._transplantar(z, y)
            y.esquerda = z.esquerda
            y.esquerda.pai = y
            y.cor = z.cor
        if cor_removida == PRETO:
            self._corrigir_exclusao(x)

    def _corrigir_exclusao(self, x: NoRubroNegro) -> None:
        while x is not self.raiz and x.cor == PRETO:
            if x is x.pai.esquerda:
                irmao = x.pai.direita
                if irmao.cor == VERMELHO:
                    irmao.cor = PRETO
                    x.pai.cor = VERMELHO
                    self._rotacionar_esquerda(x.pai)
                    irmao = x.pai.direita
                if irmao.esquerda.cor == PRETO and irmao.direita.cor == PRETO:
                    irmao.cor = VERMELHO
                    self.log.append(f"irmão {irmao.chave if irmao is not self.nil else 'nil'} → vermelho (déficit sobe)")
                    x = x.pai
                else:
                    if irmao.direita.cor == PRETO:
                        irmao.esquerda.cor = PRETO
                        irmao.cor = VERMELHO
                        self._rotacionar_direita(irmao)
                        irmao = x.pai.direita
                    irmao.cor = x.pai.cor
                    x.pai.cor = PRETO
                    irmao.direita.cor = PRETO
                    self._rotacionar_esquerda(x.pai)
                    x = self.raiz
            else:
                irmao = x.pai.esquerda
                if irmao.cor == VERMELHO:
                    irmao.cor = PRETO
                    x.pai.cor = VERMELHO
                    self._rotacionar_direita(x.pai)
                    irmao = x.pai.esquerda
                if irmao.esquerda.cor == PRETO and irmao.direita.cor == PRETO:
                    irmao.cor = VERMELHO
                    self.log.append(f"irmão {irmao.chave if irmao is not self.nil else 'nil'} → vermelho (déficit sobe)")
                    x = x.pai
                else:
                    if irmao.esquerda.cor == PRETO:
                        irmao.direita.cor = PRETO
                        irmao.cor = VERMELHO
                        self._rotacionar_esquerda(irmao)
                        irmao = x.pai.esquerda
                    irmao.cor = x.pai.cor
                    x.pai.cor = PRETO
                    irmao.esquerda.cor = PRETO
                    self._rotacionar_direita(x.pai)
                    x = self.raiz
        x.cor = PRETO

    # -------------------------------------------------------------- auxiliares
    def _minimo(self, no: NoRubroNegro) -> NoRubroNegro:
        while no.esquerda is not self.nil:
            no = no.esquerda
        return no

    def _em_ordem(self, no: NoRubroNegro, saida: list[Imovel]) -> None:
        if no is self.nil:
            return
        self._em_ordem(no.esquerda, saida)
        saida.append(no.valor)
        self._em_ordem(no.direita, saida)

    def _contar(self, no: NoRubroNegro) -> int:
        if no is self.nil:
            return 0
        return 1 + self._contar(no.esquerda) + self._contar(no.direita)

    def _altura(self, no: NoRubroNegro) -> int:
        if no is self.nil:
            return 0
        return 1 + max(self._altura(no.esquerda), self._altura(no.direita))

    def _checar(self, no, minimo, maximo, problemas: list[str]) -> int | None:
        if no is self.nil:
            return 1
        if no.cor == VERMELHO and (no.esquerda.cor == VERMELHO or no.direita.cor == VERMELHO):
            problemas.append(f"id {no.chave}: nó vermelho com filho vermelho")
        if minimo is not None and no.chave <= minimo:
            problemas.append(f"id {no.chave}: chave menor ou igual ao limite inferior {minimo}")
        if maximo is not None and no.chave >= maximo:
            problemas.append(f"id {no.chave}: chave maior ou igual ao limite superior {maximo}")
        if no.esquerda is not self.nil and no.esquerda.pai is not no:
            problemas.append(f"id {no.chave}: pai do filho esquerdo incorreto")
        if no.direita is not self.nil and no.direita.pai is not no:
            problemas.append(f"id {no.chave}: pai do filho direito incorreto")
        esq = self._checar(no.esquerda, minimo, no.chave, problemas)
        dir = self._checar(no.direita, no.chave, maximo, problemas)
        if esq is None or dir is None:
            return None
        if esq != dir:
            problemas.append(f"id {no.chave}: alturas-negras diferentes ({esq} e {dir})")
        return esq + (1 if no.cor == PRETO else 0)
