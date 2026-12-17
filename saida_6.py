#Saida missão formiga, fungo, janela, especie e haste 
def executar():

    # ==================================================
    # GIRO COM DUAS RODAS
    # ==================================================
    #
    # giro(angle, start_speed, target_speed,
    #      end_speed, ramp_up_deg, ramp_down_deg)
    #
    # EXEMPLO:
    # giro(90, 60, 80, 60, 20, 30)
    #
    # ==================================================

    # saída 6, m 6, 7, 13 e 12 e 11

    andar(700, 0, 50, 80, 30, 100, 50)

    direita(90, 50, 40, 40, 20, 30)

    subir_garra_esquerda(250, 200)

    andar(30, 0, 50, 80, 30, 100, 50)

    descer_garra_esquerda(195, 190)

    andar(-400, 0, 50, 80, 30, 100, 50)

    esquerda (45, 50, 40, 40, 20, 30)

    subir_garra_direita(195, 190)

    andar(100, 0, 20, 60, 30, 100, 20)

    descer_garra_direita(150, 300)

    andar(-110, 0, 20, 80, 30, 100, 50)

    esquerda (130, 50, 40, 40, 20, 30)

    andar(-400, 0, 20, 80, 30, 100, 50)

    esquerda (40, 50, 40, 40, 20, 30)

    andar(-200, 0, 20, 80, 30, 100, 50)
    
    andar(230, 0, 20, 80, 30, 100, 50)

    esquerda (70, 50, 40, 40, 20, 30)

    andar(600, 0, 50, 80, 30, 100, 50)



  
    return True
