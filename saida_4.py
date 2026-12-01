from base import *

CONFIGURADA = True


def executar():

    print("SAIDA 4")

    andar(690, 100)
    girar(-60, 100)
    esperar(500)
    girar(45, 100)
    andar(-655, 100)

    return True


# Apertou "Run" com este arquivo aberto? Roda o controlador (main).
if __name__ == "__main__":
    import main