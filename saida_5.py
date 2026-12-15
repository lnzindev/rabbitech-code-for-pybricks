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
     def executar():   

     andar(650, 0, 50, 80, 30, 70, 50)

     esquerda(67, 73, 90, 90, 70, 60)

     direita(60, 60, 30 ,40 ,70 ,80)

     andar(-140, 0, 50, 80, 30, 70, 50)

     esquerda(80, 50, 80, 70, 60, 70)

     andar(-80, 0, 50, 80, 30, 70, 50)

     andar(400, 0, 50, 80, 30, 70, 50)

     direita(90, 60, 30 ,40 ,70 ,80)

     andar(360, 0, 50, 80, 30, 70, 50)

     subir_garra_direita(-600,500)

     esquerda(38, 50, 60, 80, 90, 70)

     descer_garra_direita(300,500)

     direita(60, 60, 30 ,40 ,70 ,80)

     andar(650, 0, 100, 80, 30, 70, 50)

    return True