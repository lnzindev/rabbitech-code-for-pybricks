
# ==========================================================
# RABBITECH - MAIN
# Pybricks MicroPython 3.6.1
#
# TRACAO: MOTORES E/F
# GARRAS: MOTORES C/D
#
# COMANDOS DAS SAIDAS:
# andar(200, 900)
# direita(90, 500)
# esquerda(90, 500)
# subir_garra(90, 300)
# ==========================================================

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Direction, Port
from pybricks.pupdevices import Motor
from pybricks.tools import wait, StopWatch


# ==========================================================
# HUB
# ==========================================================

hub = PrimeHub()
hub.system.set_stop_button(None)


# ==========================================================
# MOTORES
# ==========================================================

mL = Motor(Port.E, Direction.COUNTERCLOCKWISE)
mR = Motor(Port.F, Direction.CLOCKWISE)

garra_esquerda = Motor(Port.C)
garra_direita = Motor(Port.D)


# ==========================================================
# CONFIGURACOES
# ==========================================================

DIAMETRO_RODA = 56

# Correcao para manter o robo reto
KP_ANDAR = 4.0
CORRECAO_MAXIMA = 150

# Controle dos giros
TOLERANCIA_GIRO = 3.5
TOLERANCIA_FINAL_GIRO = 5.0
TIMEOUT_GIRO = 5000

VELOCIDADE_MINIMA_GIRO = 100
FATOR_GIRO = 8

# Sentido das garras
SENTIDO_SUBIR_ESQ = 1
SENTIDO_DESCER_ESQ = -1

SENTIDO_SUBIR_DIR = -1
SENTIDO_DESCER_DIR = 1


# ==========================================================
# PARADA DE EMERGENCIA
# ==========================================================

class ParadaEmergencia(Exception):
    pass


def verificar_parada():

    if Button.CENTER in hub.buttons.pressed():

        parar_todos()

        raise ParadaEmergencia()


# ==========================================================
# FUNCOES AUXILIARES
# ==========================================================

def limitar(valor, minimo, maximo):

    return max(minimo, min(maximo, valor))


def esperar_imu():

    while not hub.imu.ready():

        verificar_parada()
        wait(10)


def stop_robot():

    mL.hold()
    mR.hold()


def parar_todos():

    mL.hold()
    mR.hold()

    garra_esquerda.hold()
    garra_direita.hold()


def esperar(tempo):

    relogio = StopWatch()

    while relogio.time() < tempo:

        verificar_parada()
        wait(10)


def erro_angular(alvo, atual):

    erro = (alvo - atual + 180) % 360 - 180

    if erro == -180 and alvo - atual > 0:
        erro = 180

    return erro


# ==========================================================
# 1. ANDAR RETO
# ==========================================================
#
# COMANDO:
# andar(distancia_mm, velocidade)
#
# EXEMPLOS:
# andar(200, 900)    # Frente 200 mm
# andar(-200, 900)   # Tras 200 mm
#
# distancia_mm = distancia em milimetros.
# velocidade = velocidade dos motores em graus/segundo.
#
# A direcao e corrigida pelo giroscopio.
#
# ==========================================================

def andar(distancia_mm, velocidade):

    esperar_imu()

    if distancia_mm == 0:
        parar_todos()
        return True

    if velocidade <= 0:
        raise ValueError("A velocidade deve ser maior que zero")

    sentido = 1 if distancia_mm > 0 else -1
    velocidade = abs(velocidade)

    # Converter milimetros em graus dos motores
    alvo_motor = (
        abs(distancia_mm) * 360
        / (3.14159265 * DIAMETRO_RODA)
    )

    # Preparar sensores
    parar_todos()

    hub.imu.reset_heading(0)

    mL.reset_angle(0)
    mR.reset_angle(0)

    while True:

        verificar_parada()

        # Distancia percorrida pelas duas rodas
        distancia_atual = (
            abs(mL.angle()) + abs(mR.angle())
        ) / 2

        if distancia_atual >= alvo_motor:
            break

        # Corrigir direcao pelo giroscopio
        erro = erro_angular(
            0,
            hub.imu.heading()
        )

        correcao_max = min(
            CORRECAO_MAXIMA,
            velocidade * 0.25
        )

        correcao = limitar(
            erro * KP_ANDAR,
            -correcao_max,
            correcao_max
        )

        velocidade_esq = sentido * (
            velocidade + correcao
        )

        velocidade_dir = sentido * (
            velocidade - correcao
        )

        # Controlar os motores em graus/segundo
        mL.run(
            limitar(
                velocidade_esq,
                -velocidade,
                velocidade
            )
        )

        mR.run(
            limitar(
                velocidade_dir,
                -velocidade,
                velocidade
            )
        )

        wait(5)

    stop_robot()

    return True


# ==========================================================
# 2. GIROS COM DUAS RODAS
# ==========================================================
#
# COMANDOS:
#
# direita(90, 500)
# esquerda(90, 500)
#
# angulo = angulo do giro em graus.
# velocidade = velocidade dos motores em graus/segundo.
#
# Positivo no giroscopio = direita.
# Negativo no giroscopio = esquerda.
#
# ==========================================================

def executar_giro(angulo, velocidade, uma_roda=False):

    esperar_imu()

    if angulo == 0:
        parar_todos()
        return True

    if velocidade <= 0:
        raise ValueError("A velocidade deve ser maior que zero")

    sentido = 1 if angulo > 0 else -1
    alvo = abs(angulo) * sentido
    velocidade_maxima = abs(velocidade)

    velocidade_minima = min(
        VELOCIDADE_MINIMA_GIRO,
        velocidade_maxima
    )

    parar_todos()

    hub.imu.reset_heading(0)

    wait(20)

    relogio = StopWatch()

    # Preparar giro com uma roda
    if uma_roda:

        if sentido > 0:
            mR.hold()
        else:
            mL.hold()

    # Executar giro
    while relogio.time() < TIMEOUT_GIRO:

        verificar_parada()

        atual = hub.imu.heading()

        erro = erro_angular(
            alvo,
            atual
        )

        # Chegou ao alvo
        if abs(erro) <= TOLERANCIA_GIRO:
            break

        # Impedir que continue depois de ultrapassar
        if erro * sentido <= 0:
            break

        # Reduzir velocidade conforme aproxima do alvo
        velocidade_atual = min(
            velocidade_maxima,
            max(
                velocidade_minima,
                abs(erro) * FATOR_GIRO
            )
        )

        # Giro com duas rodas
        if not uma_roda:

            mL.run(sentido * velocidade_atual)
            mR.run(-sentido * velocidade_atual)

        # Giro com uma roda
        else:

            if sentido > 0:
                mL.run(velocidade_atual)
            else:
                mR.run(velocidade_atual)

        wait(5)

    parar_todos()

    wait(50)

    angulo_real = hub.imu.heading()

    # Mostrar apenas os graus no Hub
    hub.display.number(round(angulo_real))

    print("ANGULO PROGRAMADO:", alvo)
    print("ANGULO REAL:", round(angulo_real))

    erro_final = abs(
        erro_angular(alvo, angulo_real)
    )

    if erro_final > TOLERANCIA_FINAL_GIRO:

        raise RuntimeError(
            "GIRO FORA DA TOLERANCIA: "
            + str(round(erro_final))
        )

    return True


# ==========================================================
# GIRO PARA DIREITA
# ==========================================================

def direita(angulo, velocidade):

    return executar_giro(
        abs(angulo),
        velocidade,
        False
    )


# ==========================================================
# GIRO PARA ESQUERDA
# ==========================================================

def esquerda(angulo, velocidade):

    return executar_giro(
        -abs(angulo),
        velocidade,
        False
    )


# ==========================================================
# GIRO COM UMA RODA
# ==========================================================

def direita_uma_roda(angulo, velocidade):

    return executar_giro(
        abs(angulo),
        velocidade,
        True
    )


def esquerda_uma_roda(angulo, velocidade):

    return executar_giro(
        -abs(angulo),
        velocidade,
        True
    )


# ==========================================================
# GIRO GENERICO
# ==========================================================

def giro(angulo, velocidade):

    return executar_giro(
        angulo,
        velocidade,
        False
    )


def giro_com_uma_roda(angulo, velocidade):

    return executar_giro(
        angulo,
        velocidade,
        True
    )


# ==========================================================
# 3. MOVIMENTO DAS GARRAS
# ==========================================================

def mover_garra(motor, angulo, velocidade):

    verificar_parada()

    motor.run_angle(
        velocidade,
        angulo,
        wait=False
    )

    while not motor.done():

        verificar_parada()
        wait(10)

    return True


def mover_duas_garras(
    angulo_esq,
    angulo_dir,
    velocidade
):

    verificar_parada()

    garra_esquerda.run_angle(
        velocidade,
        angulo_esq,
        wait=False
    )

    garra_direita.run_angle(
        velocidade,
        angulo_dir,
        wait=False
    )

    while (
        not garra_esquerda.done()
        or not garra_direita.done()
    ):

        verificar_parada()
        wait(10)

    return True


# ==========================================================
# 4. SUBIR AS DUAS GARRAS
# ==========================================================

def subir_garra(angulo, velocidade):

    return mover_duas_garras(
        SENTIDO_SUBIR_ESQ * abs(angulo),
        SENTIDO_SUBIR_DIR * abs(angulo),
        velocidade
    )


# ==========================================================
# 5. DESCER AS DUAS GARRAS
# ==========================================================

def descer_garra(angulo, velocidade):

    return mover_duas_garras(
        SENTIDO_DESCER_ESQ * abs(angulo),
        SENTIDO_DESCER_DIR * abs(angulo),
        velocidade
    )


# ==========================================================
# 6. SUBIR GARRA ESQUERDA
# ==========================================================

def subir_garra_esquerda(angulo, velocidade):

    return mover_garra(
        garra_esquerda,
        SENTIDO_SUBIR_ESQ * abs(angulo),
        velocidade
    )


# ==========================================================
# 7. DESCER GARRA ESQUERDA
# ==========================================================

def descer_garra_esquerda(angulo, velocidade):

    return mover_garra(
        garra_esquerda,
        SENTIDO_DESCER_ESQ * abs(angulo),
        velocidade
    )


# ==========================================================
# 8. SUBIR GARRA DIREITA
# ==========================================================

def subir_garra_direita(angulo, velocidade):

    return mover_garra(
        garra_direita,
        SENTIDO_SUBIR_DIR * abs(angulo),
        velocidade
    )


# ==========================================================
# 9. DESCER GARRA DIREITA
# ==========================================================

def descer_garra_direita(angulo, velocidade):

    return mover_garra(
        garra_direita,
        SENTIDO_DESCER_DIR * abs(angulo),
        velocidade
    )


# ==========================================================
# 10. PARAR E ESPERAR
# ==========================================================

# esperar(500) = aguardar meio segundo
# stop_robot() = parar tracao
# parar_todos() = parar todos os motores


# ==========================================================
# CONTROLADOR SEQUENCIAL RABBITECH
# ==========================================================

def iniciar_controlador():

    import saida_1
    import saida_2
    import saida_3
    import saida_4
    import saida_5
    import saida_6
    import saida_7
    import saida_8

    SAIDAS = [
        saida_1,
        saida_2,
        saida_3,
        saida_4,
        saida_5,
        saida_6,
        saida_7,
        saida_8
    ]

    # Disponibilizar comandos para todas as saidas

    comandos = {
        "andar": andar,
        "direita": direita,
        "esquerda": esquerda,
        "giro": giro,
        "giro_com_uma_roda": giro_com_uma_roda,
        "direita_uma_roda": direita_uma_roda,
        "esquerda_uma_roda": esquerda_uma_roda,
        "subir_garra": subir_garra,
        "descer_garra": descer_garra,
        "subir_garra_esquerda": subir_garra_esquerda,
        "descer_garra_esquerda": descer_garra_esquerda,
        "subir_garra_direita": subir_garra_direita,
        "descer_garra_direita": descer_garra_direita,
        "esperar": esperar,
        "stop_robot": stop_robot,
        "parar_todos": parar_todos
    }

    for programa in SAIDAS:

        for nome, funcao in comandos.items():

            setattr(programa, nome, funcao)

    # Conferir arquivos das missoes

    for numero, programa in enumerate(SAIDAS):

        if not callable(getattr(programa, "executar", None)):

            print("SAIDA SEM EXECUTAR:", numero + 1)
            return

    selecionada = 0

    esperar_imu()

    while hub.buttons.pressed():
        wait(20)

    # Ciclo principal

    while True:

        # Mostrar numero da saida selecionada
        hub.display.number(selecionada + 1)

        botoes = hub.buttons.pressed()

        # Botao central: emergencia
        if Button.CENTER in botoes:

            parar_todos()
            return

        # Botao esquerdo: executar saida
        if Button.LEFT in botoes:

            while Button.LEFT in hub.buttons.pressed():

                if Button.CENTER in hub.buttons.pressed():

                    parar_todos()
                    return

                wait(10)

            numero_atual = selecionada + 1

            try:

                print("EXECUTANDO SAIDA:", numero_atual)

                resultado = SAIDAS[selecionada].executar()

                parar_todos()

                if resultado is False:

                    print("FALHA NA SAIDA:", numero_atual)
                    hub.display.number(numero_atual)
                    return

                print("SAIDA CONCLUIDA:", numero_atual)

                if selecionada < len(SAIDAS) - 1:

                    selecionada += 1

                else:

                    print("TODAS AS SAIDAS CONCLUIDAS")
                    hub.display.number(numero_atual)
                    return

            except ParadaEmergencia:

                parar_todos()
                hub.display.number(numero_atual)
                return

            except Exception as erro:

                parar_todos()

                print("ERRO NA SAIDA:", numero_atual)
                print(erro)

                hub.display.number(numero_atual)
                return

        wait(10)


# ==========================================================
# INICIAR
# ==========================================================
# Executar o controlador somente quando a main for aberta diretamente
if __name__ == "__main__":
    iniciar_controlador()
