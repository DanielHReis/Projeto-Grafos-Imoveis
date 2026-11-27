"""Catálogo de imóveis indexado por três árvores implementadas do zero.

Execução:
    python main.py            -> menu interativo
    python main.py --demo     -> demonstração completa com figuras em output/
    python main.py --testes   -> roda os testes de invariantes
    python main.py --fotos    -> gera as duas fotos da k-D (grafo e espaço)
"""

from __future__ import annotations

import sys
from pathlib import Path

from data.imoveis import gerar_imoveis
from models import Imovel
from trees.kdtree import ArvoreKD
from trees.rbtree import ArvoreRubroNegra
from trees.two_three_four import Arvore234
from visualization.draw import (
    desenhar_234,
    desenhar_kd,
    desenhar_kd_espaco,
    desenhar_rb,
)


class Catalogo:
    """Integra os três índices sobre o mesmo conjunto de imóveis."""

    def __init__(self):
        self.imoveis: dict[int, Imovel] = {}
        self.rb = ArvoreRubroNegra()
        self.arvore234 = Arvore234()
        self.kd = ArvoreKD()
        for imovel in gerar_imoveis():
            self._inserir(imovel)

    def _inserir(self, imovel: Imovel) -> None:
        self.imoveis[imovel.id] = imovel
        self.rb.inserir(imovel)
        self.arvore234.inserir(imovel)
        self.kd.inserir(imovel)

    def inserir(self, imovel: Imovel) -> bool:
        if imovel.id in self.imoveis:
            antigo = self.imoveis[imovel.id]
            # Upsert: o id não cria novo nó, mas se preço/coordenada mudarem é
            # preciso retirar e reinserir o objeto nos índices que usam essas chaves.
            chaves_mudaram = (
                antigo.preco != imovel.preco
                or antigo.latitude != imovel.latitude
                or antigo.longitude != imovel.longitude
            )
            if chaves_mudaram:
                self.arvore234.remover_imovel(antigo)
                self.kd.remover(antigo)
            antigo.latitude, antigo.longitude = imovel.latitude, imovel.longitude
            antigo.preco, antigo.bairro, antigo.area = imovel.preco, imovel.bairro, imovel.area
            if chaves_mudaram:
                self.arvore234.inserir(antigo)
                self.kd.inserir(antigo)
            self.rb.inserir(antigo)
            return False
        self._inserir(imovel)
        return True

    def excluir(self, identificador: int, incluir_kd: bool = True) -> bool:
        """Exclui o id dos índices. ``incluir_kd=False`` preserva a k-D intacta."""
        imovel = self.imoveis.get(identificador)
        if imovel is None:
            return False
        self.rb.remover(identificador)
        self.arvore234.remover_imovel(imovel)
        if incluir_kd:
            self.kd.remover(imovel)
        else:
            self.imoveis[identificador] = imovel
        return True

    def validar(self) -> dict[str, list[str]]:
        return {
            "Rubro-Negra": self.rb.validar_invariantes(),
            "2-3-4": self.arvore234.validar_invariantes(),
            "k-D": self.kd.validar_invariantes(),
        }

    def resumo(self) -> None:
        print("\n=== ESTADO ATUAL ===")
        print(f"Imóveis cadastrados: {len(self.imoveis)}")
        print(f"Rubro-Negra: {self.rb.contar_nos()} nós, altura {self.rb.altura()}")
        print(f"2-3-4:       {self.arvore234.contar_nos()} nós, altura {self.arvore234.altura()}")
        print(f"k-D:         {self.kd.contar_nos()} nós, altura {self.kd.altura()}")
        for nome, problemas in self.validar().items():
            print(f"  invariantes {nome}: {'OK' if not problemas else problemas}")


# --------------------------------------------------------------------------- demo
def demonstracao_completa(diretorio: str = "output") -> None:
    pasta = Path(diretorio)
    pasta.mkdir(parents=True, exist_ok=True)
    catalogo = Catalogo()
    imoveis = list(catalogo.imoveis.values())

    print("=" * 74)
    print("DEMONSTRAÇÃO COMPLETA — CATÁLOGO DE IMÓVEIS COM BUSCA GEOGRÁFICA")
    print("=" * 74)
    print(f"\n[1] Dataset carregado: {len(imoveis)} imóveis (mínimo exigido: 21).")
    print("    Chaves: Rubro-Negra = id | 2-3-4 = preço | k-D = (latitude, longitude).")
    print("    Política de repetição: id repetido atualiza; preço/coordenada repetidos")
    print("    são guardados em lista de duplicatas no nó.")

    print("\n[2] RUBRO-NEGRA — primeiras inserções e correções (log real da execução):")
    for linha in catalogo.rb.log[:16]:
        print("    •", linha)
    desenhar_rb(catalogo.rb, pasta / "01_rubro_negra_insercao.png")
    print("    Figura: output/01_rubro_negra_insercao.png")

    print("\n[3] 2-3-4 — divisões de nó (splits) durante as inserções:")
    for linha in catalogo.arvore234.log[:16]:
        print("    •", linha)
    desenhar_234(catalogo.arvore234, pasta / "02_234_insercao.png")
    print("    Figura: output/02_234_insercao.png")

    print("\n[4] k-D — grafo de nós e arestas, com eixos alternados (lat, lon, lat...):")
    for linha in catalogo.kd.log[:10]:
        print("    •", linha)
    desenhar_kd(catalogo.kd, pasta / "03_kd_grafo.png")
    print("    Figura: output/03_kd_grafo.png")

    print("\n[5] BUSCAS:")
    alvo_id = 7
    encontrado = catalogo.rb.buscar(alvo_id)
    print(f"    Rubro-Negra, id {alvo_id}: {encontrado}")
    faixa = catalogo.arvore234.buscar_faixa(300000, 450000)
    print(f"    2-3-4, preços entre 300k e 450k: {len(faixa)} imóveis")
    for imovel in faixa:
        print("      ", imovel)
    consulta = (-19.9300, -43.9300)
    vizinho, distancia = catalogo.kd.vizinho_mais_proximo(*consulta)
    print(f"    k-D, vizinho de {consulta}: #{vizinho.id} a {distancia:.2f} km")
    raio = catalogo.kd.buscar_raio(*consulta, 0.8)
    print(f"    k-D, imóveis em até 0,8 km: {[item.id for item, _ in raio]}")
    desenhar_kd(catalogo.kd, pasta / "04_kd_vizinho.png", destaque_id=vizinho.id)
    print("    Figura: output/04_kd_vizinho.png")

    print("\n[6] EXCLUSÃO COM BALANCEAMENTO — imóvel #16 (preço repetido):")
    for arvore in (catalogo.rb, catalogo.arvore234, catalogo.kd):
        arvore.limpar_log()
    print("    excluindo #16 da Rubro-Negra e da 2-3-4 ...",
          catalogo.excluir(16, incluir_kd=False))
    print("    Rubro-Negra:", *catalogo.rb.log, sep="\n      ")
    print("    2-3-4:", *catalogo.arvore234.log, sep="\n      ")
    print("    k-D: mantida intacta de propósito — a árvore k-D não sofre exclusão nesta demonstração.")
    catalogo.arvore234.limpar_log()
    print("    removendo a chave inteira 350000 da 2-3-4 ...", catalogo.arvore234.remover(350000))
    print("    2-3-4 (continuação):", *catalogo.arvore234.log, sep="\n      ")

    print("\n[7] VERIFICAÇÃO FINAL DOS INVARIANTES:")
    catalogo.resumo()

    desenhar_rb(catalogo.rb, pasta / "05_rubro_negra_pos_exclusao.png",
                "Rubro-Negra após exclusões")
    desenhar_234(catalogo.arvore234, pasta / "06_234_pos_exclusao.png",
                 "2-3-4 após exclusões")
    desenhar_kd(catalogo.kd, pasta / "07_kd_grafo_final.png",
                "Árvore k-D — grafo final (sem exclusões)")
    print("\nFiguras geradas em output/. Demonstração concluída.")


# --------------------------------------------------------------- fotos da k-D
def gerar_fotos_kd(diretorio: str = "output") -> None:
    """Gera as duas visões da k-D: grafo de nós e espaço lat/lon."""
    pasta = Path(diretorio)
    pasta.mkdir(parents=True, exist_ok=True)
    arvore = Catalogo().kd
    desenhar_kd(arvore, pasta / "03_kd_grafo.png",
                "Árvore k-D — grafo de nós e arestas")
    desenhar_kd_espaco(arvore, pasta / "03_kd_espaco.png",
                       "Árvore k-D — visão espacial (lat/lon)")
    print("Duas fotos geradas:")
    print("  output/03_kd_grafo.png  (grafo de nós e arestas)")
    print("  output/03_kd_espaco.png (pontos e planos de divisão lat/lon)")


# ------------------------------------------------------------------------------- CLI
def _ler_inteiro(mensagem: str) -> int:
    while True:
        try:
            return int(input(mensagem).strip())
        except ValueError:
            print("  Digite um número inteiro válido.")


def _ler_real(mensagem: str) -> float:
    while True:
        try:
            return float(input(mensagem).strip())
        except ValueError:
            print("  Digite um número decimal válido.")


def menu_interativo() -> None:
    catalogo = Catalogo()
    print("Catálogo de imóveis — árvores Rubro-Negra, 2-3-4 e k-D")
    while True:
        print(
            "\n1. Inserir imóvel\n"
            "2. Excluir imóvel por id (nas três árvores)\n"
            "3. Buscar por id (Rubro-Negra)\n"
            "4. Buscar por faixa de preço (2-3-4)\n"
            "5. Buscar vizinho / imóveis próximos (k-D)\n"
            "6. Mostrar estado e invariantes\n"
            "7. Gerar figuras em output/\n"
            "8. Executar demonstração completa\n"
            "9. Gerar as duas fotos da k-D (grafo e espaço)\n"
            "0. Sair"
        )
        opcao = input("\nOpção: ").strip()
        if opcao == "0":
            print("Até logo!")
            return
        if opcao == "1":
            identificador = _ler_inteiro("  id: ")
            latitude = _ler_real("  latitude: ")
            longitude = _ler_real("  longitude: ")
            preco = _ler_real("  preço: ")
            bairro = input("  bairro: ").strip()
            area = _ler_real("  área (m²): ")
            imovel = Imovel(identificador, latitude, longitude, preco, bairro, area)
            acao = "inserido" if catalogo.inserir(imovel) else "atualizado (upsert)"
            print(f"  Imóvel #{identificador} {acao}.")
            print("  Rubro-Negra:", *catalogo.rb.log[-4:], sep="\n    ")
            print("  2-3-4:", *catalogo.arvore234.log[-4:], sep="\n    ")
            print("  k-D:", *catalogo.kd.log[-4:], sep="\n    ")
        elif opcao == "2":
            identificador = _ler_inteiro("  id a excluir: ")
            print("  Excluído:" if catalogo.excluir(identificador) else "  id não encontrado.")
        elif opcao == "3":
            encontrado = catalogo.rb.buscar(_ler_inteiro("  id: "))
            print(" ", encontrado if encontrado else "não encontrado")
        elif opcao == "4":
            minimo = _ler_real("  preço mínimo: ")
            maximo = _ler_real("  preço máximo: ")
            resultados = catalogo.arvore234.buscar_faixa(minimo, maximo)
            print(f"  {len(resultados)} imóvel(is):")
            for imovel in resultados:
                print("   ", imovel)
        elif opcao == "5":
            latitude = _ler_real("  latitude: ")
            longitude = _ler_real("  longitude: ")
            vizinho, distancia = catalogo.kd.vizinho_mais_proximo(latitude, longitude)
            print(f"  Vizinho: {vizinho} ({distancia:.2f} km)")
            raio = _ler_real("  raio de busca (km): ")
            resultados = catalogo.kd.buscar_raio(latitude, longitude, raio)
            print(f"  {len(resultados)} imóvel(is) no raio:")
            for imovel, dist in resultados:
                print(f"    {dist:6.2f} km — {imovel}")
        elif opcao == "6":
            catalogo.resumo()
        elif opcao == "7":
            pasta = Path("output")
            desenhar_rb(catalogo.rb, pasta / "rubro_negra.png")
            desenhar_234(catalogo.arvore234, pasta / "arvore_234.png")
            desenhar_kd(catalogo.kd, pasta / "kdtree.png")
            print("  Figuras salvas em output/.")
        elif opcao == "8":
            demonstracao_completa()
        elif opcao == "9":
            gerar_fotos_kd()
        else:
            print("  Opção inválida.")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demonstracao_completa()
    elif "--fotos" in sys.argv:
        gerar_fotos_kd()
    elif "--testes" in sys.argv:
        import unittest

        suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
        resultado = unittest.TextTestRunner(verbosity=2).run(suite)
        sys.exit(0 if resultado.wasSuccessful() else 1)
    else:
        menu_interativo()
