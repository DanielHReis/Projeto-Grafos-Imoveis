"""Testes de invariantes e das três operações exigidas (inserir, excluir, buscar)."""

import math
import unittest

from data.imoveis import gerar_imoveis
from main import Catalogo
from models import Imovel
from trees.kdtree import ArvoreKD, distancia_km
from trees.rbtree import ArvoreRubroNegra
from trees.two_three_four import Arvore234


class TestDataset(unittest.TestCase):
    def test_minimo_de_nos(self):
        self.assertGreaterEqual(len(gerar_imoveis()), 21)


class TestCatalogoIntegrado(unittest.TestCase):
    def test_upsert_com_chaves_alteradas(self):
        catalogo = Catalogo()
        atualizado = Imovel(1, -19.9000, -43.9000, 123456, "Centro", 10.0)
        self.assertFalse(catalogo.inserir(atualizado))
        self.assertEqual(catalogo.rb.buscar(1).preco, 123456)
        self.assertEqual([item.id for item in catalogo.arvore234.buscar(123456)], [1])
        self.assertEqual([item.id for item in catalogo.kd.buscar(-19.9000, -43.9000)], [1])
        self.assertEqual(len(catalogo.imoveis), 25)
        for nome, problemas in catalogo.validar().items():
            self.assertEqual(problemas, [], f"invariantes de {nome}")

    def test_exclusao_nas_tres_arvores(self):
        catalogo = Catalogo()
        self.assertTrue(catalogo.excluir(1))
        self.assertIsNone(catalogo.rb.buscar(1))
        self.assertNotIn(1, [item.id for item in catalogo.arvore234.buscar(420000)])
        self.assertNotIn(1, [item.id for item in catalogo.kd.buscar(-19.9321, -43.9402)])
        for problemas in catalogo.validar().values():
            self.assertEqual(problemas, [])

    def test_exclusao_preservando_a_kd(self):
        catalogo = Catalogo()
        self.assertTrue(catalogo.excluir(16, incluir_kd=False))
        self.assertIsNone(catalogo.rb.buscar(16))
        self.assertEqual(catalogo.kd.contar_nos(), 24)
        self.assertEqual(
            {item.id for item in catalogo.kd.buscar(-19.9299, -43.9299)}, {16, 25}
        )
        for problemas in catalogo.validar().values():
            self.assertEqual(problemas, [])


class TestRubroNegro(unittest.TestCase):
    def test_insercao_busca_e_invariantes(self):
        arvore = ArvoreRubroNegra()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            self.assertTrue(arvore.inserir(imovel))
        self.assertEqual(arvore.contar_nos(), 25)
        self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual([item.id for item in arvore.em_ordem()], list(range(1, 26)))
        for imovel in imoveis:
            self.assertEqual(arvore.buscar(imovel.id).preco, imovel.preco)
        self.assertIsNone(arvore.buscar(999))

    def test_exclusao_com_rebalanceamento(self):
        arvore = ArvoreRubroNegra()
        for imovel in gerar_imoveis():
            arvore.inserir(imovel)
        for identificador in (1, 3, 5, 7, 11, 13, 17, 19, 23, 25):
            self.assertTrue(arvore.remover(identificador))
            self.assertEqual(arvore.validar_invariantes(), [], f"falhou após remover {identificador}")
            self.assertIsNone(arvore.buscar(identificador))
        self.assertEqual(arvore.contar_nos(), 15)
        self.assertFalse(arvore.remover(1))

    def test_atualizacao_de_duplicata_de_id(self):
        arvore = ArvoreRubroNegra()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            arvore.inserir(imovel)
        alterado = imoveis[0]
        alterado.preco = 999999
        self.assertFalse(arvore.inserir(alterado))
        self.assertEqual(arvore.contar_nos(), 25)
        self.assertEqual(arvore.buscar(alterado.id).preco, 999999)
        self.assertTrue(any("atualização" in linha for linha in arvore.log))


class TestArvore234(unittest.TestCase):
    def test_insercao_duplicatas_e_invariantes(self):
        arvore = Arvore234()
        for imovel in gerar_imoveis():
            arvore.inserir(imovel)
        self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual(len(arvore.imoveis()), 25)
        self.assertEqual(len(arvore.buscar(350000)), 4)
        self.assertEqual([item.preco for item in arvore.buscar_faixa(175000, 990000)],
                         sorted(item.preco for item in gerar_imoveis()))
        self.assertEqual(arvore.buscar(123456), [])

    def test_busca_por_faixa_conferida_com_forca_bruta(self):
        arvore = Arvore234()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            arvore.inserir(imovel)
        for minimo, maximo in ((200000, 300000), (350000, 350000), (500000, 700000),
                               (1000000, 2000000), (0, 100000)):
            esperado = {item.id for item in imoveis if minimo <= item.preco <= maximo}
            obtido = {item.id for item in arvore.buscar_faixa(minimo, maximo)}
            self.assertEqual(obtido, esperado, f"faixa {minimo}-{maximo}")

    def test_exclusao_de_todas_as_chaves(self):
        arvore = Arvore234()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            arvore.inserir(imovel)
        chaves = sorted({item.preco for item in imoveis})
        for chave in chaves:
            self.assertTrue(arvore.remover(chave))
            self.assertEqual(arvore.validar_invariantes(), [], f"falhou após remover {chave}")
            self.assertEqual(arvore.buscar(chave), [])
        self.assertIsNone(arvore.raiz)
        self.assertEqual(len(arvore.imoveis()), 0)

    def test_remover_um_imovel_especifico(self):
        arvore = Arvore234()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            arvore.inserir(imovel)
        self.assertTrue(arvore.remover_imovel(imoveis[1]))
        self.assertEqual(len(arvore.buscar(350000)), 3)
        self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual(len(arvore.imoveis()), 24)


class TestArvoreKD(unittest.TestCase):
    def test_construcao_balanceada_e_invariantes(self):
        arvore = ArvoreKD()
        imoveis = gerar_imoveis()
        arvore.construir_balanceada(imoveis)
        self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual(len(arvore.imoveis()), 25)
        self.assertEqual(arvore.contar_nos(), 24)  # um ponto repetido compartilha nó

    def test_insercao_e_duplicatas(self):
        arvore = ArvoreKD()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            arvore.inserir(imovel)
        self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual(len(arvore.imoveis()), 25)
        self.assertEqual(arvore.contar_nos(), 24)
        self.assertEqual({item.id for item in arvore.buscar(-19.9299, -43.9299)}, {16, 25})

    def test_vizinho_mais_proximo_e_raio(self):
        arvore = ArvoreKD()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            arvore.inserir(imovel)
        alvo = (-19.9300, -43.9300)
        vizinho, distancia = arvore.vizinho_mais_proximo(*alvo)
        esperado = min(imoveis, key=lambda item: distancia_km(
            (item.latitude, item.longitude), alvo))
        self.assertEqual(vizinho.id, esperado.id)
        self.assertTrue(math.isclose(distancia, distancia_km(
            (esperado.latitude, esperado.longitude), alvo), rel_tol=1e-9))

        raio = 0.8
        bruta = {item.id for item in imoveis if distancia_km(
            (item.latitude, item.longitude), alvo) <= raio}
        por_arvore = {item.id for item, _ in arvore.buscar_raio(*alvo, raio)}
        self.assertEqual(por_arvore, bruta)

    def test_exclusao_e_reconstrucao(self):
        arvore = ArvoreKD()
        imoveis = gerar_imoveis()
        for imovel in imoveis:
            arvore.inserir(imovel)
        self.assertTrue(arvore.remover(imoveis[15]))  # id 16
        self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual([item.id for item in arvore.buscar(-19.9299, -43.9299)], [25])
        self.assertTrue(arvore.remover(imoveis[24]))  # id 25
        self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual(arvore.buscar(-19.9299, -43.9299), [])
        for imovel in imoveis[:10]:
            self.assertTrue(arvore.remover(imovel))
            self.assertEqual(arvore.validar_invariantes(), [])
        self.assertEqual(len(arvore.imoveis()), 13)


if __name__ == "__main__":
    unittest.main(verbosity=2)
