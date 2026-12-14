
# ==========================================================
# RABBITECH - MAIN
# Pybricks MicroPython 3.6.1
#
# TRACAO: MOTORES E/F
# GARRAS: MOTORES C/D
#
# ANDAR:
# andar(750, 900)
# andar(750, 0, 50, 80, 30, 100, 50)
#
# GIROS:
# direita(90, 500)
# esquerda(90, 500)
#
# GARRAS:
# subir_garra(90, 300)
# ==========================================================

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Direction, Port
from pybricks.pupdevices import Motor
from pybricks.tools import wait, StopWatch


# ==========================================================
# 1. HUB
# ==========================================================

hub = PrimeHub()
hub.system.set_stop_button(None)


# ==========================================================
# 2. MOTORES
# ==========================================================

mL = Motor(Port.E, Direction.COUNTERCLOCKWISE)
mR = Motor(Port.F, Direction.CLOCKWISE)

garra_esquerda = Motor(Port.C)
garra_direita = Motor(Port.D)


# ==========================================================
# 3. CONFIGURACOES
# ==========================================================

DIAMETRO_RODA = 56

# Velocidade usada quando a saida utiliza o formato antigo
VELOCIDADE_PADRAO_ANDAR = 900

# Controle de trajetoria
KP_ANDAR = 4.0
CORRECAO_MAXIMA = 100

# Aceleracao e desaceleracao do andar
VELOCIDADE_INICIAL_ANDAR = 180
VELOCIDADE_FINAL_ANDAR = 120
TAMANHO_RAMPA_ANDAR = 350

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
# 4. PARADA DE EMERGENCIA
# ==========================================================

class ParadaEmergencia(Exception):
    pass


def verificar_parada():

    if Button.CENTER in hub.buttons.pressed():

        parar_todos()

        raise ParadaEmergencia()


# ==========================================================
# 5. FUNCOES AUXILIARES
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
# 6. ANDAR
# ==========================================================
#
# FORMATO ATUAL:
# andar(distancia, velocidade)
#
# FORMATO ANTIGO ACEITO:
# andar(distancia, 0, 50, 80, 30, 100, 50)
#
# IMPORTANTE:
# Os seis parametros extras do formato antigo ainda nao
# estao associados aos controles originais. Por isso, esse
# formato usa VELOCIDADE_PADRAO_ANDAR.
#
# O movimento possui:
# - Aceleracao progressiva
# - Desaceleracao antes de chegar
# - Correcao de direcao pelo giroscopio
#
# ==========================================================

def andar(distancia_mm, *parametros):

    esperar_imu()

    if distancia_mm == 0:

        stop_robot()
        return True

    # Identificar o formato do comando

    if len(parametros) == 0:

        velocidade = VELOCIDADE_PADRAO_ANDAR

    elif len(parametros) == 1:

        velocidade = parametros[0]

    elif len(parametros) == 6:

        # Formato antigo com seis parametros adicionais.
        # A velocidade usada sera a padrao configurada acima.

        velocidade = VELOCIDADE_PADRAO_ANDAR

    else:

        raise TypeError(
            "Use andar(distancia, velocidade) "
            "ou andar(distancia, 0, 50, 80, 30, 100, 50)"
        )

    if velocidade <= 0:

        raise ValueError("Velocidade deve ser maior que zero")

    sentido = 1 if distancia_mm > 0 else -1
    velocidade = abs(velocidade)

    # Converter distancia em graus dos motores

    alvo_motor = (
        abs(distancia_mm) * 360
        / (3.14159265 * DIAMETRO_RODA)
    )

    # Preparar motores e giroscopio

    mL.stop()
    mR.stop()

    wait(50)

    hub.imu.reset_heading(0)

    mL.reset_angle(0)
    mR.reset_angle(0)

    # Definir tamanho da rampa

    tamanho_rampa = min(
        TAMANHO_RAMPA_ANDAR,
        max(80, alvo_motor / 2)
    )

    velocidade_inicio = min(
        VELOCIDADE_INICIAL_ANDAR,
        velocidade
    )

    velocidade_final = min(
        VELOCIDADE_FINAL_ANDAR,
        velocidade
    )

    # ======================================================
    # EXECUTAR MOVIMENTO
    # ======================================================

    while True:

        verificar_parada()

        # Distancia percorrida

        distancia_atual = (
            abs(mL.angle()) + abs(mR.angle())
        ) / 2

        restante = alvo_motor - distancia_atual

        if restante <= 0:

            break

        # ==================================================
        # ACELERACAO PROGRESSIVA
        # ==================================================

        progresso = min(
            1,
            distancia_atual / tamanho_rampa
        )

        velocidade_aceleracao = (
            velocidade_inicio
            + (velocidade - velocidade_inicio) * progresso
        )

        # ==================================================
        # DESACELERACAO FINAL
        # ==================================================

        fator_frenagem = min(
            1,
            restante / tamanho_rampa
        )

        velocidade_frenagem = (
            velocidade_final
            + (velocidade - velocidade_final)
            * fator_frenagem
        )

        velocidade_atual = min(
            velocidade_aceleracao,
            velocidade_frenagem
        )

        # ==================================================
        # CORRECAO PELO GIROSCOPIO
        # ==================================================

        erro = erro_angular(
            0,
            hub.imu.heading()
        )

        correcao_limite = min(
            CORRECAO_MAXIMA,
            velocidade_atual * 0.20
        )

        correcao = limitar(
            erro * KP_ANDAR,
            -correcao_limite,
            correcao_limite
        )

        velocidade_esq = sentido * (
            velocidade_atual + correcao
        )

        velocidade_dir = sentido * (
            velocidade_atual - correcao
        )

        # Limitar velocidade dos motores

        velocidade_esq = limitar(
            velocidade_esq,
            -velocidade_atual,
            velocidade_atual
        )

        velocidade_dir = limitar(
            velocidade_dir,
            -velocidade_atual,
            velocidade_atual
        )

        # Acionar motores

        mL.run(velocidade_esq)
        mR.run(velocidade_dir)

        wait(10)

    # Finalizar movimento

    stop_robot()

    return True


# ==========================================================
# 7. GIROS COM DUAS RODAS OU UMA RODA
# ==========================================================

def executar_giro(angulo, velocidade, uma_roda=False):

    esperar_imu()

    if angulo == 0:

        stop_robot()
        return True

    if velocidade <= 0:

        raise ValueError("Velocidade deve ser maior que zero")

    sentido = 1 if angulo > 0 else -1

    alvo = abs(angulo) * sentido

    velocidade_maxima = abs(velocidade)

    velocidade_minima = min(
        VELOCIDADE_MINIMA_GIRO,
        velocidade_maxima
    )

    stop_robot()

    hub.imu.reset_heading(0)

    wait(50)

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

        # Ultrapassou o alvo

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
# 8. GIRO PARA DIREITA
# ==========================================================

def direita(angulo, velocidade):

    return executar_giro(
        abs(angulo),
        velocidade,
        False
    )


# ==========================================================
# 9. GIRO PARA ESQUERDA
# ==========================================================

def esquerda(angulo, velocidade):

    return executar_giro(
        -abs(angulo),
        velocidade,
        False
    )


# ==========================================================
# 10. GIRO COM UMA RODA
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
# 11. GIRO GENERICO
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
# 12. MOVIMENTO DAS GARRAS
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
# 13. SUBIR AS DUAS GARRAS
# ==========================================================

def subir_garra(angulo, velocidade):

    return mover_duas_garras(
        SENTIDO_SUBIR_ESQ * abs(angulo),
        SENTIDO_SUBIR_DIR * abs(angulo),
        velocidade
    )


# ==========================================================
# 14. DESCER AS DUAS GARRAS
# ==========================================================

def descer_garra(angulo, velocidade):

    return mover_duas_garras(
        SENTIDO_DESCER_ESQ * abs(angulo),
        SENTIDO_DESCER_DIR * abs(angulo),
        velocidade
    )


# ==========================================================
# 15. GARRA ESQUERDA
# ==========================================================

def subir_garra_esquerda(angulo, velocidade):

    return mover_garra(
        garra_esquerda,
        SENTIDO_SUBIR_ESQ * abs(angulo),
        velocidade
    )


def descer_garra_esquerda(angulo, velocidade):

    return mover_garra(
        garra_esquerda,
        SENTIDO_DESCER_ESQ * abs(angulo),
        velocidade
    )


# ==========================================================
# 16. GARRA DIREITA
# ==========================================================

def subir_garra_direita(angulo, velocidade):

    return mover_garra(
        garra_direita,
        SENTIDO_SUBIR_DIR * abs(angulo),
        velocidade
    )


def descer_garra_direita(angulo, velocidade):

    return mover_garra(
        garra_direita,
        SENTIDO_DESCER_DIR * abs(angulo),
        velocidade
    )


# ==========================================================
# 17. CONTROLADOR SEQUENCIAL RABBITECH
# ==========================================================

def iniciar_controlador():

    # Importar missoes

    try:

        import saida_1
        import saida_2
        import saida_3
        import saida_4
        import saida_5
        import saida_6
        import saida_7
        import saida_8

    except Exception as erro:

        print("ERRO AO IMPORTAR MISSOES:")
        print(erro)

        parar_todos()
        return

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

    # Comandos disponibilizados para as missoes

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
        "parar_todos": parar_todos,

        "verificar_parada": verificar_parada
    }

    # Disponibilizar comandos nos arquivos das missoes

    for programa in SAIDAS:

        for nome, funcao in comandos.items():

            setattr(programa, nome, funcao)

    # Conferir se todas as missoes possuem executar()

    for numero, programa in enumerate(SAIDAS):

        if not callable(
            getattr(programa, "executar", None)
        ):

            print("SAIDA SEM EXECUTAR:", numero + 1)

            parar_todos()
            return

    # Comecar pela saida 1

    selecionada = 0

    esperar_imu()

    while hub.buttons.pressed():

        wait(20)

    print("RABBITECH PRONTO")
    print("PRESSIONE ESQUERDO PARA EXECUTAR")

    # ======================================================
    # CICLO PRINCIPAL
    # ======================================================

    while True:

        hub.display.number(selecionada + 1)

        botoes = hub.buttons.pressed()

        # Botao central: emergencia

        if Button.CENTER in botoes:

            parar_todos()

            print("CONTROLADOR PARADO")

            return

        # Botao esquerdo: executar missao

        if Button.LEFT in botoes:

            # Esperar soltar o botao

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

                # Avancar automaticamente

                if selecionada < len(SAIDAS) - 1:

                    selecionada += 1

                else:

                    print("TODAS AS SAIDAS CONCLUIDAS")

                    hub.display.number(numero_atual)

                    return

            except ParadaEmergencia:

                parar_todos()

                print("PARADA DE EMERGENCIA")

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
# 18. INICIAR
# ==========================================================

if __name__ == "__main__":

    iniciar_controlador()
