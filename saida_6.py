def executar():

    andar(700, 0, 50, 80, 30, 100, 50)

    direita(90, 50, 40, 40, 20, 30)

    subir_garra_esquerda(250, 200)

    andar(40, 0, 50, 80, 30, 100, 50)

    descer_garra_esquerda(195, 190)

    # Verifica a orientação:
    # Se estiver em 90°, dá ré.
    # Se não estiver, alinha em 90° e depois dá ré.
    alinhar_90_e_dar_re(400, 90, 80, 30, 100, 50)
    
    esquerda(45, 50, 40, 40, 20, 30)
    andar(400, 0, 50, 80, 30, 100, 50)

    return True