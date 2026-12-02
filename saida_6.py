from base import *

CONFIGURADA = False  # Marque True quando cadastrar uma rota real.

def executar():
    usar_perfil("garra_pesada")
    

   andar(200,100)
   andar (453, 400)
   girar (-60, 200)
   girar (20, 200)
   girar (-25, 200)
   andar (50, 100)
   girar (60, 200)
   andar (-180, 400)
   girar (-73, 200)''
   frente (350, 400)


    return True


# Apertou "Run" com este arquivo aberto? Roda o controlador (main).
if __name__ == "__main__":
    import main
