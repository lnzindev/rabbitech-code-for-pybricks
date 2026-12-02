from base import *

CONFIGURADA = False  # Marque True quando cadastrar uma rota real.

def executar():
    usar_perfil("garra_pesada")
   
    andar (200, 300)
    andar (380, 600)
    girar_curva (-60, 100, 200)
    girar_curva (60, 45, 200)
    andar (-130, 600)
    girar (-89, 300)
    andar (300, 400)
    girar (90, 300)
    esperar (100)
    andar (100, 400)
    garra_esquerda (-150, 300)
    garra_esquerda (100, 100)
    garra_direita (-700, 800)
    andar (280, 800)
    girar (-70, 200)
    garra_direita (300, 800)
   

    
    return True


# Apertou "Run" com este arquivo aberto? Roda o controlador (main).
if __name__ == "__main__":
    import main
