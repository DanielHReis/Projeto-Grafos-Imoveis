"""Plotagem feita à mão com matplotlib.

A biblioteca é usada apenas para desenhar retângulos, círculos e linhas.
Nenhuma biblioteca de árvore/grafo é utilizada: o layout é calculado aqui
por recorrência sobre os nós das nossas próprias classes.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle


def _salvar(figura, caminho: str | Path) -> None:
    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(destino, dpi=150, bbox_inches="tight")
    plt.close(figura)


def desenhar_rb(arvore, caminho: str | Path, titulo: str = "Árvore Rubro-Negra") -> None:
    """Desenha a Rubro-Negra; vermelho = 'V', preto = 'P'."""
    figura, eixo = plt.subplots(figsize=(13, 7))
    posicoes: dict = {}

    def layout(no, profundidade: int) -> None:
        if no is arvore.nil:
            return
        layout(no.esquerda, profundidade + 1)
        posicoes[no] = (float(len(posicoes)), float(-profundidade))
        layout(no.direita, profundidade + 1)

    layout(arvore.raiz, 0)

    def arestas(no) -> None:
        if no is arvore.nil:
            return
        x, y = posicoes[no]
        for filho in (no.esquerda, no.direita):
            if filho is not arvore.nil:
                fx, fy = posicoes[filho]
                eixo.plot([x, fx], [y, fy], color="#555555", linewidth=1.2, zorder=1)
                arestas(filho)

    arestas(arvore.raiz)
    for no, (x, y) in posicoes.items():
        cor = "#d62728" if no.cor == "V" else "#222222"
        eixo.add_patch(Circle((x, y), 0.38, facecolor=cor, edgecolor="black", zorder=2))
        eixo.text(x, y, str(no.chave), color="white", ha="center", va="center",
                  fontsize=9, fontweight="bold", zorder=3)

    eixo.set_title(
        f"{titulo} — {len(posicoes)} nós, altura {arvore.altura()}\n"
        "vermelho = V | preto = P | nil (preto) omitido",
        fontsize=12,
    )
    eixo.axis("off")
    _salvar(figura, caminho)


def desenhar_234(arvore, caminho: str | Path, titulo: str = "Árvore 2-3-4") -> None:
    """Desenha cada nó como uma caixa com 1 a 3 chaves.

    Layout bottom-up: a largura horizontal de cada nó é a soma das larguras dos
    filhos (ou a largura da própria caixa, o que for maior). Assim as caixas
    nunca se sobrepõem, mesmo com nós de 3 chaves.
    """
    if arvore.raiz is None:
        figura, eixo = plt.subplots(figsize=(8, 4))
        eixo.set_title(f"{titulo} — árvore vazia")
        eixo.axis("off")
        _salvar(figura, caminho)
        return

    VERTICAL = 1.5

    def largura_caixa(no) -> float:
        return 0.85 * len(no.chaves) + 0.5

    # 1) larguras bottom-up
    larguras: dict = {}

    def calc_largura(no) -> float:
        if no.folha:
            larguras[no] = largura_caixa(no)
            return larguras[no]
        total = sum(calc_largura(f) for f in no.filhos)
        larguras[no] = max(total, largura_caixa(no))
        return larguras[no]

    calc_largura(arvore.raiz)

    # 2) posições top-down
    posicoes: dict = {}

    def posicionar(no, esquerda: float, profundidade: int) -> None:
        if no.folha:
            x = esquerda + larguras[no] / 2
        else:
            total_filhos = sum(larguras[f] for f in no.filhos)
            x = esquerda + total_filhos / 2
        posicoes[no] = (x, float(-profundidade * VERTICAL))
        if not no.folha:
            cursor = esquerda
            for filho in no.filhos:
                posicionar(filho, cursor, profundidade + 1)
                cursor += larguras[filho]

    posicionar(arvore.raiz, 0.0, 0)

    largura_total = larguras[arvore.raiz]
    altura_total = arvore.altura() * VERTICAL + 1.2
    figura, eixo = plt.subplots(figsize=(max(10, largura_total * 0.9), max(6, altura_total)))

    def arestas(no) -> None:
        if no is None or no.folha:
            return
        x, y = posicoes[no]
        for filho in no.filhos:
            fx, fy = posicoes[filho]
            eixo.plot([x, fx], [y - 0.32, fy + 0.32], color="#555555",
                      linewidth=1.2, zorder=1)
            arestas(filho)

    arestas(arvore.raiz)
    for no, (x, y) in posicoes.items():
        largura = largura_caixa(no)
        eixo.add_patch(
            Rectangle((x - largura / 2, y - 0.32), largura, 0.64,
                      facecolor="#dbeafe", edgecolor="#1e3a8a", linewidth=1.5, zorder=2)
        )
        rotulos = " | ".join(f"{chave/1000:.0f}k" for chave in no.chaves)
        eixo.text(x, y, rotulos, ha="center", va="center", fontsize=9,
                  color="#1e3a8a", fontweight="bold", zorder=3)

    eixo.set_title(
        f"{titulo} — {arvore.contar_nos()} nós, altura {arvore.altura()}\n"
        "chaves em milhares de R$ | todas as folhas na mesma profundidade",
        fontsize=12,
    )
    eixo.axis("off")
    eixo.set_xlim(-0.5, largura_total + 0.5)
    eixo.set_ylim(-altura_total, 0.8)
    _salvar(figura, caminho)


def desenhar_kd(
    arvore,
    caminho: str | Path,
    titulo: str = "Árvore k-D (grafo de nós)",
    destaque_id: int | None = None,
) -> None:
    """Desenha a k-D como grafo: círculos = nós, linhas = arestas pai→filho.

    A posição horizontal vem da ordem em-ordem pela chave (latitude, longitude);
    a vertical vem da profundidade. A cor do nó mostra o eixo de decisão:
    azul = latitude, laranja = longitude. Um contorno dourado destaca o vizinho
    encontrado na consulta, quando informado.
    """
    if arvore.raiz is None:
        figura, eixo = plt.subplots(figsize=(8, 4))
        eixo.set_title(f"{titulo} — árvore vazia")
        eixo.axis("off")
        _salvar(figura, caminho)
        return

    VERTICAL = 1.4
    HORIZONTAL = 1.15
    posicoes: dict = {}

    def layout(no, profundidade: int) -> None:
        if no is None:
            return
        layout(no.esquerda, profundidade + 1)
        posicoes[no] = (float(len(posicoes) * HORIZONTAL),
                        float(-profundidade * VERTICAL))
        layout(no.direita, profundidade + 1)

    layout(arvore.raiz, 0)

    largura = max(12, len(posicoes) * HORIZONTAL)
    altura = max(6, arvore.altura() * VERTICAL + 1.5)
    figura, eixo = plt.subplots(figsize=(largura, altura))

    def arestas(no) -> None:
        if no is None:
            return
        x, y = posicoes[no]
        for filho in (no.esquerda, no.direita):
            if filho is not None:
                fx, fy = posicoes[filho]
                eixo.plot([x, fx], [y, fy], color="#555555",
                          linewidth=1.3, zorder=1)
                arestas(filho)

    arestas(arvore.raiz)

    for no, (x, y) in posicoes.items():
        eh_latitude = no.eixo == 0
        cor = "#2563eb" if eh_latitude else "#ea580c"
        ids = [no.imovel.id] + [item.id for item in no.duplicatas]
        destacado = destaque_id is not None and destaque_id in ids
        contorno = "#f59e0b" if destacado else "black"
        espessura = 3.2 if destacado else 1.2
        eixo.add_patch(
            Circle((x, y), 0.42, facecolor=cor, edgecolor=contorno,
                   linewidth=espessura, zorder=2)
        )
        rotulo = f"#{no.imovel.id}\n{'lat' if eh_latitude else 'lon'}"
        if no.duplicatas:
            rotulo += "\n+" + ", ".join(f"#{item.id}" for item in no.duplicatas)
        eixo.text(x, y, rotulo, color="white", ha="center", va="center",
                  fontsize=7.5, fontweight="bold", zorder=3)

    eixo.set_title(
        f"{titulo} — {arvore.contar_nos()} nós, altura {arvore.altura()}\n"
        "azul = decide por latitude | laranja = decide por longitude"
        + (" | dourado = vizinho da consulta" if destaque_id is not None else ""),
        fontsize=12,
    )
    eixo.axis("off")
    eixo.set_xlim(-1, len(posicoes) * HORIZONTAL)
    eixo.set_ylim(-altura + 0.6, 1.1)
    _salvar(figura, caminho)


def desenhar_kd_espaco(
    arvore,
    caminho: str | Path,
    titulo: str = "Árvore k-D 2D (lat/lon)",
    consulta: tuple[float, float] | None = None,
) -> None:
    """Versão anterior: pontos no espaço e planos de divisão lat/lon.

    Mantida como material de apoio para explicar geometricamente a k-D.
    A figura usada como grafo é a de ``desenhar_kd``.
    """
    figura, eixo = plt.subplots(figsize=(9, 7))
    imoveis = arvore.imoveis()
    if not imoveis:
        eixo.set_title("Árvore k-D vazia")
        eixo.axis("off")
        _salvar(figura, caminho)
        return

    latitudes = [item.latitude for item in imoveis]
    longitudes = [item.longitude for item in imoveis]
    margem_lat = max((max(latitudes) - min(latitudes)) * 0.08, 0.005)
    margem_lon = max((max(longitudes) - min(longitudes)) * 0.08, 0.005)
    xmin, xmax = min(longitudes) - margem_lon, max(longitudes) + margem_lon
    ymin, ymax = min(latitudes) - margem_lat, max(latitudes) + margem_lat
    cores = ["#2563eb", "#dc2626"]

    def divisoes(no, x0, x1, y0, y1, profundidade=0) -> None:
        if no is None:
            return
        cor = cores[profundidade % 2]
        if no.eixo == 0:
            y = no.ponto[0]
            eixo.plot([x0, x1], [y, y], color=cor, linewidth=1.4, alpha=0.8)
            divisoes(no.esquerda, x0, x1, y0, y, profundidade + 1)
            divisoes(no.direita, x0, x1, y, y1, profundidade + 1)
        else:
            x = no.ponto[1]
            eixo.plot([x, x], [y0, y1], color=cor, linewidth=1.4, alpha=0.8)
            divisoes(no.esquerda, x0, x, y0, y1, profundidade + 1)
            divisoes(no.direita, x, x1, y0, y1, profundidade + 1)

    divisoes(arvore.raiz, xmin, xmax, ymin, ymax)
    for item in imoveis:
        eixo.scatter(item.longitude, item.latitude, s=45, color="#111827", zorder=5)
        eixo.annotate(f"#{item.id}", (item.longitude, item.latitude),
                      xytext=(4, 4), textcoords="offset points", fontsize=8, zorder=6)
    if consulta is not None:
        eixo.scatter([consulta[1]], [consulta[0]], s=180, marker="*",
                     color="#f59e0b", edgecolor="black", zorder=7, label="consulta")

    eixo.set_xlim(xmin, xmax)
    eixo.set_ylim(ymin, ymax)
    eixo.set_xlabel("longitude")
    eixo.set_ylabel("latitude")
    eixo.set_title(
        f"{titulo} — {arvore.contar_nos()} nós, altura {arvore.altura()}\n"
        "azul = divisão por latitude | vermelho = divisão por longitude",
        fontsize=12,
    )
    eixo.grid(alpha=0.2)
    if consulta is not None:
        eixo.legend(loc="best")
    _salvar(figura, caminho)
