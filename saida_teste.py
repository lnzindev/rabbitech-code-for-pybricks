
# ==================================================
# RABBITECH - SAIDA DE TESTE
# EXECUTAR ANTES DAS MISSOES OFICIAIS
# ==================================================

# Importar os comandos da main sem iniciar o menu.
# A main precisa ter a chamada do controlador protegida
# por: if __name__ == "__main__":

if __name__ == "__main__":

    import main as comandos

    andar = comandos.andar
    direita = comandos.direita
    esquerda = comandos.esquerda

    subir_garra_esquerda = comandos.subir_garra_esquerda
    descer_garra_esquerda = comandos.descer_garra_esquerda

    parar_todos = comandos.parar_todos


# ==================================================
# TESTE DOS MOVIMENTOS
# ==================================================

def executar():

    # 1. ANDAR 100 MM PARA FRENTE
    andar(100, 300)

    # 2. GIRAR 45 GRAUS PARA A DIREITA
    direita(45, 250)

    # 3. GIRAR 45 GRAUS PARA A ESQUERDA
    esquerda(45, 250)

    # 4. LEVANTAR A GARRA ESQUERDA
    subir_garra_esquerda(30, 150)

    # 5. DESCER A GARRA ESQUERDA
    descer_garra_esquerda(30, 150)

    # 6. ANDAR 100 MM PARA TRAS
    andar(-100, 300)

    return True


# ==================================================
# EXECUTAR TESTE INDIVIDUAL
# ==================================================

if __name__ == "__main__":

    try:

        executar()

        print("TESTE CONCLUIDO")

    except Exception as erro:

        print("ERRO NO TESTE:", erro)
        raise

    finally:

        parar_todos()
