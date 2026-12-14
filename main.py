# ==========================================================
# RABBITECH - MAIN
# Pybricks MicroPython 3.6.1
#
# TRACAO: MOTORES E/F
# GARRAS: MOTORES C/D
#
# ANDAR:
# andar(750, 0, 50, 80, 30, 100, 50)
#
# GIROS:
# direita(90, 60, 80, 60, 20, 30)
# esquerda(90, 60, 80, 60, 20, 30)
#
# GARRAS:
# subir_garra_esquerda(190, 300)
# ==========================================================

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Direction, Port
from pybricks.pupdevices import Motor
from pybricks.tools import wait, StopWatch


# ==========================================================
# 1. HUB E MOTORES
# ==========================================================

hub = PrimeHub()
hub.system.set_stop_button(None)

mL = Motor(Port.E, Direction.COUNTERCLOCKWISE)
mR = Motor(Port.F, Direction.CLOCKWISE)

garra_esquerda = Motor(Port.C)
garra_direita = Motor(Port.D)


# ==========================================================
# 2. CONFIGURACOES
# ==========================================================

DIAMETRO_RODA = 56

# PID original da trajetoria reta
KP_G = 2.0
KD_G = 0.5

# PID original dos giros
KP_T = 1.5
KD_T = 0.3

TOLERANCIA_GIRO = 1.0
TOLERANCIA_FINAL_GIRO = 5.0
TIMEOUT_GIRO = 3000

# Protecao contra movimento reto que nao termina
TIMEOUT_ANDAR_MINIMO = 5000
TIMEOUT_ANDAR_POR_MM = 20

# Sentido das garras
SENTIDO_SUBIR_ESQ = 1
SENTIDO_DESCER_ESQ = -1
SENTIDO_SUBIR_DIR = -1
SENTIDO_DESCER_DIR = 1


# ==========================================================
# 3. PARADA DE EMERGENCIA
# ==========================================================

class ParadaEmergencia(Exception):
    pass


def verificar_parada():
    if Button.CENTER in hub.buttons.pressed():
        parar_todos()
        raise ParadaEmergencia()


# ==========================================================
# 4. FUNCOES AUXILIARES
# ==========================================================

def limitar(valor, minimo=-100, maximo=100):
    return max(minimo, min(maximo, valor))


def validar_perfil(start_speed, target_speed, end_speed,
                   ramp_up_deg, ramp_down_deg):
    velocidades = (start_speed, target_speed, end_speed)

    for velocidade in velocidades:
        if velocidade < 0 or velocidade > 100:
            raise ValueError("Velocidades devem ficar entre 0 e 100")

    if target_speed <= 0:
        raise ValueError("A velocidade principal deve ser maior que zero")

    if ramp_up_deg < 0 or ramp_down_deg < 0:
        raise ValueError("As rampas nao podem ser negativas")


def esperar_imu():
    while not hub.imu.ready():
        verificar_parada()
        wait(10)


def stop_robot():
    mL.hold()
    mR.hold()
    wait(30)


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


def get_ramp_speed(current, total, start_sp, target_sp,
                   end_sp, up_deg, down_deg):
    """Perfil original de aceleracao e desaceleracao."""
    current = max(0, current)
    remaining = total - current

    if current < up_deg and up_deg > 0:
        speed = start_sp + (target_sp - start_sp) * (current / up_deg)
    elif remaining < down_deg and down_deg > 0:
        speed = end_sp + (target_sp - end_sp) * (
            max(0, remaining) / down_deg
        )
    else:
        speed = target_sp

    return limitar(speed, 0, 100)


# ==========================================================
# 5. ANDAR COM DISTANCIA EM MILIMETROS
# ==========================================================
#
# andar(distancia_mm, target_angle, start_speed,
#       target_speed, end_speed, ramp_up_deg, ramp_down_deg)
#
# Exemplo:
# andar(750, 0, 50, 80, 30, 100, 50)
#
# distancia_mm: distancia real em milimetros.
# target_angle: direcao desejada no giroscopio.
# start_speed: potencia inicial em porcentagem (0 a 100).
# target_speed: potencia principal em porcentagem (0 a 100).
# end_speed: potencia final em porcentagem (0 a 100).
# ramp_up_deg: aceleracao medida em graus dos motores.
# ramp_down_deg: desaceleracao medida em graus dos motores.
#
# Os valores de velocidade sao usados em Motor.dc(), como no
# codigo antigo. Nao sao graus por segundo.
# ==========================================================

def andar(distancia_mm, target_angle, start_speed, target_speed,
          end_speed, ramp_up_deg, ramp_down_deg):

    esperar_imu()

    if distancia_mm == 0:
        stop_robot()
        return True

    validar_perfil(
        start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg
    )

    sentido = 1 if distancia_mm > 0 else -1

    # Converter mm para graus de rotacao do motor.
    # A medicao das rodas continua sendo feita em graus.
    alvo_motor = (
        abs(distancia_mm) * 360
        / (3.14159265 * DIAMETRO_RODA)
    )

    mL.stop()
    mR.stop()
    wait(50)

    hub.imu.reset_heading(0)
    mL.reset_angle(0)
    mR.reset_angle(0)

    ultimo_erro = 0
    relogio = StopWatch()
    timeout_andar = max(
        TIMEOUT_ANDAR_MINIMO,
        int(abs(distancia_mm) * TIMEOUT_ANDAR_POR_MM)
    )

    while True:
        verificar_parada()

        # Media das duas rodas, em graus dos motores.
        atual = (abs(mL.angle()) + abs(mR.angle())) / 2
        restante = alvo_motor - atual

        if restante <= 0:
            break

        if relogio.time() > timeout_andar:
            stop_robot()
            raise RuntimeError("TEMPO LIMITE EXCEDIDO AO ANDAR")

        # Aceleracao e desaceleracao originais.
        velocidade_atual = get_ramp_speed(
            atual,
            alvo_motor,
            start_speed,
            target_speed,
            end_speed,
            ramp_up_deg,
            ramp_down_deg
        )

        # Correcao PD pelo giroscopio.
        erro = erro_angular(target_angle, hub.imu.heading())
        correcao = (
            erro * KP_G
            + (erro - ultimo_erro) * KD_G
        )

        # Ao andar de re, inverte-se a correcao diferencial para
        # manter a mesma direcao desejada no giroscopio.
        correcao *= sentido

        potencia_esq = limitar(velocidade_atual + correcao)
        potencia_dir = limitar(velocidade_atual - correcao)

        mL.dc(int(round(sentido * potencia_esq)))
        mR.dc(int(round(sentido * potencia_dir)))

        ultimo_erro = erro
        wait(2)

    stop_robot()
    return True


# ==========================================================
# 6. GIRO COM DUAS RODAS OU UMA RODA
# ==========================================================
#
# giro(angle, start_speed, target_speed, end_speed,
#      ramp_up_deg, ramp_down_deg)
#
# As velocidades sao porcentagens de potencia (0 a 100).
# As rampas sao medidas em graus de giro do giroscopio.
# ==========================================================

def executar_giro(angle, start_speed, target_speed, end_speed,
                  ramp_up_deg, ramp_down_deg, uma_roda=False,
                  timeout=TIMEOUT_GIRO):

    esperar_imu()

    if angle == 0:
        stop_robot()
        return True

    validar_perfil(
        start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg
    )

    ultimo_erro = 0
    total_dist = abs(angle)

    stop_robot()
    hub.imu.reset_heading(0)
    wait(30)

    relogio = StopWatch()

    # Travar a roda que nao deve se mover no giro de uma roda.
    if uma_roda:
        if angle > 0:
            mR.hold()
        else:
            mL.hold()

    while relogio.time() < timeout:
        verificar_parada()

        erro = erro_angular(angle, hub.imu.heading())

        if abs(erro) < TOLERANCIA_GIRO:
            break

        girado = total_dist - abs(erro)

        velocidade_atual = get_ramp_speed(
            girado,
            total_dist,
            start_speed,
            target_speed,
            end_speed,
            ramp_up_deg,
            ramp_down_deg
        )

        # Controle PD original do giro.
        potencia = (
            erro * KP_T
            + (erro - ultimo_erro) * KD_T
        )

        potencia = max(
            -velocidade_atual,
            min(velocidade_atual, potencia)
        )

        # Mantem potencia minima para vencer o atrito, sem passar
        # da velocidade definida pelo perfil da rampa.
        potencia_minima = min(
            20 if uma_roda else 60,
            velocidade_atual
        )

        if potencia > 0:
            saida = max(potencia_minima, potencia)
        elif potencia < 0:
            saida = min(-potencia_minima, potencia)
        else:
            saida = 0

        saida = int(round(limitar(saida)))

        if not uma_roda:
            mL.dc(saida)
            mR.dc(-saida)
        else:
            if angle > 0:
                mL.dc(saida)
            else:
                mR.dc(-saida)

        ultimo_erro = erro
        wait(5)

    stop_robot()
    wait(50)

    angulo_real = hub.imu.heading()
    erro_final = abs(erro_angular(angle, angulo_real))

    print("ANGULO PROGRAMADO:", angle)
    print("ANGULO REAL:", round(angulo_real))
    hub.display.number(round(angulo_real))

    if erro_final > TOLERANCIA_FINAL_GIRO:
        raise RuntimeError(
            "GIRO FORA DA TOLERANCIA: "
            + str(round(erro_final, 1))
        )

    return True


# ==========================================================
# 7. NOMES DOS GIROS
# ==========================================================

def giro(angle, start_speed, target_speed, end_speed,
         ramp_up_deg, ramp_down_deg):
    return executar_giro(
        angle, start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg, False
    )


def direita(angle, start_speed, target_speed, end_speed,
             ramp_up_deg, ramp_down_deg):
    return executar_giro(
        abs(angle), start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg, False
    )


def esquerda(angle, start_speed, target_speed, end_speed,
              ramp_up_deg, ramp_down_deg):
    return executar_giro(
        -abs(angle), start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg, False
    )


def giro_com_uma_roda(angle, start_speed, target_speed, end_speed,
                       ramp_up_deg, ramp_down_deg):
    return executar_giro(
        angle, start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg, True
    )


def direita_uma_roda(angle, start_speed, target_speed, end_speed,
                     ramp_up_deg, ramp_down_deg):
    return executar_giro(
        abs(angle), start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg, True
    )


def esquerda_uma_roda(angle, start_speed, target_speed, end_speed,
                      ramp_up_deg, ramp_down_deg):
    return executar_giro(
        -abs(angle), start_speed, target_speed, end_speed,
        ramp_up_deg, ramp_down_deg, True
    )


# ==========================================================
# 8. GARRAS
# ==========================================================

def mover_garra(motor, angulo, velocidade):
    verificar_parada()

    motor.run_angle(velocidade, angulo, wait=False)

    while not motor.done():
        verificar_parada()
        wait(10)

    return True


def mover_duas_garras(angulo_esq, angulo_dir, velocidade):
    verificar_parada()

    garra_esquerda.run_angle(
        velocidade, angulo_esq, wait=False
    )
    garra_direita.run_angle(
        velocidade, angulo_dir, wait=False
    )

    while not garra_esquerda.done() or not garra_direita.done():
        verificar_parada()
        wait(10)

    return True


def subir_garra(angulo, velocidade):
    return mover_duas_garras(
        SENTIDO_SUBIR_ESQ * abs(angulo),
        SENTIDO_SUBIR_DIR * abs(angulo),
        velocidade
    )


def descer_garra(angulo, velocidade):
    return mover_duas_garras(
        SENTIDO_DESCER_ESQ * abs(angulo),
        SENTIDO_DESCER_DIR * abs(angulo),
        velocidade
    )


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
# 9. CONTROLADOR DAS 8 SAIDAS
#
# BOTAO ESQUERDO: seleciona a proxima saida.
# BOTAO CENTRAL: executa a saida selecionada.
# Durante a missao, CENTRAL funciona como emergencia.
# ==========================================================

def iniciar_controlador():

    try:
        import saida_teste
        import saida_1
        import saida_2
        import saida_3
        import saida_4
        import saida_5
        import saida_6
        import saida_7
        import saida_8

        SAIDAS = [
           saida_teste, saida_1, saida_2, saida_3, saida_4,
            saida_5, saida_6, saida_7, saida_8
        ]

    except Exception as erro:
        parar_todos()
        print("ERRO AO IMPORTAR MISSOES:", erro)
        return

    comandos = {
        "andar": andar,
        "giro": giro,
        "giro_com_uma_roda": giro_com_uma_roda,
        "direita": direita,
        "esquerda": esquerda,
        "direita_uma_roda": direita_uma_roda,
        "esquerda_uma_roda": esquerda_uma_roda,
        "subir_garra": subir_garra,
        "descer_garra": descer_garra,
        "subir_garra_esquerda": subir_garra_esquerda,
        "descer_garra_esquerda": descer_garra_esquerda,
        "subir_garra_direita": subir_garra_direita,
        "descer_garra_direita": descer_garra_direita,
        "esperar": esperar,
        "wait": wait,
        "stop_robot": stop_robot,
        "parar_todos": parar_todos,
        "verificar_parada": verificar_parada
    }

    for programa in SAIDAS:
        for nome, funcao in comandos.items():
            setattr(programa, nome, funcao)

    for numero, programa in enumerate(SAIDAS):
        if not callable(getattr(programa, "executar", None)):
            parar_todos()
            print("SAIDA SEM executar():", numero + 1)
            return

    selecionada = 0
    esperar_imu()

    while hub.buttons.pressed():
        wait(20)

    print("RABBITECH PRONTO")
    print("ESQUERDO: SELECIONAR | CENTRAL: EXECUTAR")

    while True:
        hub.display.number(selecionada + 1)
        botoes = hub.buttons.pressed()

        # Esquerdo: selecionar a proxima saida.
        if Button.LEFT in botoes:
            while Button.LEFT in hub.buttons.pressed():
                wait(10)

            selecionada = (selecionada + 1) % len(SAIDAS)
            wait(150)

        # Central: executar a saida selecionada.
        elif Button.CENTER in botoes:
            while Button.CENTER in hub.buttons.pressed():
                wait(10)

            wait(150)
            numero_atual = selecionada + 1

            try:
                print("EXECUTANDO SAIDA:", numero_atual)
                hub.display.text("RUN")

                resultado = SAIDAS[selecionada].executar()
                parar_todos()

                if resultado is False:
                    hub.display.text("FALHA")
                    print("FALHA NA SAIDA:", numero_atual)
                else:
                    hub.display.text("OK")
                    print("SAIDA CONCLUIDA:", numero_atual)

            except ParadaEmergencia:
                parar_todos()
                hub.display.text("STOP")
                print("PARADA DE EMERGENCIA")
                return

            except Exception as erro:
                parar_todos()
                hub.display.text("ERRO")
                print("ERRO NA SAIDA:", numero_atual)
                print(erro)

            wait(1000)

        wait(10)


# ==========================================================
# 10. INICIAR SOMENTE QUANDO ESTE ARQUIVO FOR EXECUTADO
# ==========================================================

if __name__ == "__main__":
    iniciar_controlador()
