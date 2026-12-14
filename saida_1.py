
# ==================================================
# RABBITECH - SAIDA 1
# ==================================================

# Permite executar esta saida diretamente no Pybricks,
# sem precisar iniciar o controlador da main.py.

if __name__ == "__main__":

    import main as comandos

    andar = comandos.andar
    direita = comandos.direita
    esquerda = comandos.esquerda

    subir_garra_esquerda = comandos.subir_garra_esquerda

    parar_todos = comandos.parar_todos


# ==================================================
# EXECUCAO DA MISSAO
# ==================================================

def executar():

    # 1. Andar 750 mm para frente a 900 graus/segundo
    andar(750, 900)

    # 2. Girar 90 graus para a direita a 500 graus/segundo
    direita(90, 500)

    # 3. Levantar a garra esquerda 190 graus
    subir_garra_esquerda(190, 300)

    # 4. Girar 180 graus para a esquerda
    esquerda(180, 500)

    # 5. Andar 200 mm para tras
    andar(-200, 900)

    # 6. Girar 90 graus para a direita
    direita(90, 500)

    # 7. Levantar novamente a garra esquerda 90 graus
    subir_garra_esquerda(90, 300)

    # 8. Giro final de 180 graus para a direita
    direita(180, 500)

    return True


# ==================================================
# EXECUTAR INDIVIDUALMENTE 
# ==================================================

if __name__ == "__main__":

    try:
        executar()

    finally:
        parar_todos()
