from base import *

CONFIGURADA = False  # Marque True quando cadastrar uma rota real.

def executar():
    usar_perfil("garra_pesada")
    
    andar(735, 600)
    esperar_controlado(1000)
    girar(90,600)
    esperar_controlado(1000)
    andar(90,300)
    garra_esquerda(-200,2000)
    esperar(1000)
    andar(-185,100)
    esperar(500)
    girar(-95,600)

    return True


# Apertou "Run" com este arquivo aberto? Roda o controlador (main).
if __name__ == "__main__":
    import main
