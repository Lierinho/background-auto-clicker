"""Desenha o ícone do programa (janela, bandeja e .exe)."""

from PIL import Image, ImageDraw

VERDE = "#22a55a"
CINZA = "#5b6370"


def imagem(cor=CINZA, tamanho=64):
    """Círculo colorido com um cursor de mouse branco."""
    img = Image.new("RGBA", (tamanho, tamanho), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = tamanho // 16
    d.ellipse((m, m, tamanho - m, tamanho - m), fill=cor)
    s = tamanho / 64
    cursor = [(24, 14), (24, 46), (32, 38), (38, 51), (44, 48), (38, 35), (49, 35)]
    d.polygon([(x * s, y * s) for x, y in cursor], fill="white")
    return img


def salvar_ico(caminho):
    imagem(VERDE, 256).save(caminho, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                                             (64, 64), (128, 128), (256, 256)])


if __name__ == "__main__":
    import sys
    salvar_ico(sys.argv[1] if len(sys.argv) > 1 else "icone.ico")
