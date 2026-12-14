def executar():

    # ==================================================
    # GIRO COM DUAS RODAS
    # ==================================================
    #
    # giro(angle, start_speed, target_speed,
    #      end_speed, ramp_up_deg, ramp_down_deg)
    #
    # EXEMPLO:
    #
    # giro(90, 60, 80, 60, 20, 30)
    #
    # SIGNIFICADO DOS PARAMETROS:
    #
    # angle = 90
    # Angulo que o robo deve girar.
    #
    # start_speed = 60
    # Potencia inicial do giro (60%).
    #
    # target_speed = 80
    # Potencia maxima do giro (80%).
    #
    # end_speed = 60
    # Potencia na etapa final (60%).
    #
    # ramp_up_deg = 20
    # Angulo percorrido durante a aceleracao.
    #
    # ramp_down_deg = 30
    # Ultimos graus usados para desacelerar.
    #
    # ATENCAO:
    # Os valores de aceleracao e desaceleracao
    # representam graus do giro do robo, medidos pela IMU.
    #
    # ==================================================

    giro(90, 60, 80, 60, 20, 30)

    return True