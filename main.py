
# ==========================================
# RABBITECH - MAIN COMPLETA
# Pybricks MicroPython 3.6.1
# Motores E/F: tracao
# Motores C/D: garras
# ==========================================

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Direction, Port
from pybricks.pupdevices import Motor
from pybricks.tools import wait, StopWatch


# ==========================================
# HUB
# ==========================================

hub = PrimeHub()


# ==========================================
# MOTORES
# ==========================================

mL = Motor(Port.E, Direction.COUNTERCLOCKWISE)
mR = Motor(Port.F, Direction.CLOCKWISE)

garra_esquerda = Motor(Port.C)
garra_direita = Motor(Port.D)


# ==========================================
# CONFIGURACOES
# ==========================================

# Andar reto
KP_G = 2.0
KD_G = 0.5

# Giro - controlador anterior
KP_T = 1.5
KD_T = 0.3

TOLERANCIA_GIRO = 1.0
TOLERANCIA_FINAL_GIRO = 5.0

TIMEOUT_GIRO = 3000
POTENCIA_MINIMA_GIRO = 20

# Sentido das garras
SENTIDO_SUBIR_ESQ = 1
SENTIDO_DESCER_ESQ = -1

SENTIDO_SUBIR_DIR = -1
SENTIDO_DESCER_DIR = 1


# ==========================================
# PARADA DE EMERGENCIA
# ==========================================

class ParadaEmergencia(Exception):
    pass


def verificar_parada():

    if Button.CENTER in hub.buttons.pressed():

        parar_todos()

        raise ParadaEmergencia()


# ==========================================
# FUNCOES AUXILIARES
# ==========================================

def limitar(valor, minimo=-100, maximo=100):

    return max(minimo, min(maximo, valor))


def esperar_imu():

    while not hub.imu.ready():

        verificar_parada()
        wait(10)


def stop_robot():

    mL.hold()
    mR.hold()
    wait(30)


def parar_garra():

    garra_esquerda.hold()
    garra_direita.hold()


def parar_todos():

    stop_robot()
    parar_garra()


def esperar(tempo):

    relogio = StopWatch()

    while relogio.time() < tempo:

        verificar_parada()

        restante = tempo - relogio.time()

        wait(min(10, restante))


# ==========================================
# RAMPA DE VELOCIDADE
# ==========================================

def get_ramp_speed(
    current,
    total,
    start_sp,
    target_sp,
    end_sp,
    up_deg,
    down_deg
):

    current = max(0, current)
    remaining = max(0, total - current)

    if up_deg > 0 and current < up_deg:

        speed = start_sp + (
            target_sp - start_sp
        ) * (current / up_deg)

    elif down_deg > 0 and remaining < down_deg:

        speed = end_sp + (
            target_sp - end_sp
        ) * (remaining / down_deg)

    else:

        speed = target_sp

    return limitar(abs(speed), 0, 100)


# ==========================================
# POTENCIA DO GIRO
# ==========================================

def calcular_potencia(
    erro,
    erro_anterior,
    velocidade,
    kp,
    kd,
    potencia_minima
):

    potencia = (
        kp * erro
        + kd * (erro - erro_anterior)
    )

    potencia = limitar(
        potencia,
        -velocidade,
        velocidade
    )

    if (
        abs(erro) > TOLERANCIA_GIRO
        and abs(potencia) < potencia_minima
    ):

        potencia = (
            potencia_minima
            if erro > 0
            else -potencia_minima
        )

    return limitar(
        potencia,
        -velocidade,
        velocidade
    )


# ==========================================
# ERRO ANGULAR
# ==========================================

def erro_angular(alvo, atual):

    return (alvo - atual + 180) % 360 - 180


# ==========================================
# MOSTRAR ANGULO REAL
# ==========================================

def mostrar_angulo_giro(angle):

    angulo_real = hub.imu.heading()

    # Mostrar somente graus no Hub
    hub.display.number(round(angulo_real))

    print("ANGULO PROGRAMADO:", angle)
    print("ANGULO REAL:", round(angulo_real))

    return angulo_real


# ==========================================
# CONTROLE INTERNO DOS GIROS
# ==========================================

def executar_giro(
    angle,
    start_speed,
    target_speed,
    end_speed,
    ramp_up_deg,
    ramp_down_deg,
    timeout,
    uma_roda
):

    esperar_imu()

    if angle == 0:

        stop_robot()
        return True

    # Preparar giroscopio
    stop_robot()

    hub.imu.reset_heading(0)

    wait(10)

    last_err = angle
    total_dist = abs(angle)

    relogio = StopWatch()

    atingiu_alvo = False

    # Preparar giro com uma roda
    if uma_roda:

        if angle > 0:
            mR.hold()
        else:
            mL.hold()

    # ======================================
    # LOOP PRINCIPAL
    # ======================================

    while relogio.time() < timeout:

        verificar_parada()

        atual = hub.imu.heading()

        erro = erro_angular(angle, atual)

        # Verificar chegada ao alvo
        if abs(erro) <= TOLERANCIA_GIRO:

            atingiu_alvo = True
            break

        # Distancia angular percorrida
        girado = max(
            0,
            total_dist - abs(erro)
        )

        # Rampa original
        velocidade = get_ramp_speed(
            girado,
            total_dist,
            start_speed,
            target_speed,
            end_speed,
            ramp_up_deg,
            ramp_down_deg
        )

        # Garantir potencia suficiente
        velocidade = max(
            velocidade,
            min(
                POTENCIA_MINIMA_GIRO,
                abs(target_speed)
            )
        )

        # Controle de giro
        potencia = calcular_potencia(
            erro,
            last_err,
            velocidade,
            KP_T,
            KD_T,
            min(
                POTENCIA_MINIMA_GIRO,
                velocidade
            )
        )

        # Movimentar motores
        if uma_roda:

            if angle > 0:
                mL.dc(potencia)
            else:
                mR.dc(-potencia)

        else:

            mL.dc(potencia)
            mR.dc(-potencia)

        last_err = erro

        wait(5)

    # ======================================
    # FINALIZAR E CONFERIR
    # ======================================

    stop_robot()

    wait(50)

    angulo_final = mostrar_angulo_giro(angle)

    erro_final = abs(
        erro_angular(angle, angulo_final)
    )

    # Aceitar pequena diferenca causada pela inercia
    if erro_final <= TOLERANCIA_FINAL_GIRO:

        return True

    # Falha real
    print("ERRO FINAL DO GIRO:", round(erro_final))

    raise RuntimeError(
        "GIRO NAO ATINGIU O ANGULO PROGRAMADO"
    )


# ==========================================
# GIRO COM DUAS RODAS
# ==========================================

def giro(
    angle,
    start_speed,
    target_speed,
    end_speed,
    ramp_up_deg,
    ramp_down_deg,
    timeout=TIMEOUT_GIRO
):

    return executar_giro(
        angle,
        start_speed,
        target_speed,
        end_speed,
        ramp_up_deg,
        ramp_down_deg,
        timeout,
        False
    )


# ==========================================
# GIRO COM UMA RODA
# ==========================================

def giro_com_uma_roda(
    angle,
    start_speed,
    target_speed,
    end_speed,
    ramp_up_deg,
    ramp_down_deg,
    timeout=TIMEOUT_GIRO
):

    return executar_giro(
        angle,
        start_speed,
        target_speed,
        end_speed,
        ramp_up_deg,
        ramp_down_deg,
        timeout,
        True
    )


# ==========================================
# ANDAR RETO
# ==========================================

def andar_reto(
    dist,
    target_angle,
    start_speed,
    target_speed,
    end_speed,
    ramp_up_deg,
    ramp_down_deg
):

    esperar_imu()

    if dist == 0:

        stop_robot()
        return True

    stop_robot()

    hub.imu.reset_heading(0)

    mL.reset_angle(0)
    mR.reset_angle(0)

    last_err = 0
    total = abs(dist)

    def distancia():

        return (
            abs(mL.angle())
            + abs(mR.angle())
        ) / 2

    while distancia() < total:

        verificar_parada()

        current = distancia()

        velocidade = get_ramp_speed(
            current,
            total,
            start_speed,
            target_speed,
            end_speed,
            ramp_up_deg,
            ramp_down_deg
        )

        if dist < 0:
            velocidade = -velocidade

        erro = erro_angular(
            target_angle,
            hub.imu.heading()
        )

        correcao = (
            erro * KP_G
            + (erro - last_err) * KD_G
        )

        mL.dc(
            limitar(velocidade + correcao)
        )

        mR.dc(
            limitar(velocidade - correcao)
        )

        last_err = erro

        wait(5)

    stop_robot()

    return True


# ==========================================
# MOVIMENTO DAS GARRAS
# ==========================================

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


# ==========================================
# GARRAS - COMANDOS
# ==========================================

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


# ==========================================
# CONTROLADOR SEQUENCIAL RABBITECH
# ==========================================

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

    # Disponibilizar comandos para as missoes
    for programa in SAIDAS:

        programa.giro = giro
        programa.giro_com_uma_roda = giro_com_uma_roda
        programa.andar_reto = andar_reto

        programa.subir_garra = subir_garra
        programa.descer_garra = descer_garra

        programa.subir_garra_esquerda = subir_garra_esquerda
        programa.descer_garra_esquerda = descer_garra_esquerda

        programa.subir_garra_direita = subir_garra_direita
        programa.descer_garra_direita = descer_garra_direita

        programa.esperar = esperar
        programa.wait = esperar

        programa.parar_todos = parar_todos
        programa.stop_robot = stop_robot

    # Verificar todas as saidas
    for numero, programa in enumerate(SAIDAS):

        if not callable(
            getattr(programa, "executar", None)
        ):

            print("SAIDA SEM EXECUTAR:", numero + 1)
            return

    selecionada = 0

    esperar_imu()

    # Aguardar soltar os botoes
    while hub.buttons.pressed():
        wait(20)

    # ======================================
    # CICLO PRINCIPAL
    # ======================================

    while True:

        # Mostrar numero da saida
        hub.display.number(selecionada + 1)

        botoes = hub.buttons.pressed()

        # BOTAO CENTRAL: PARADA
        if Button.CENTER in botoes:

            parar_todos()
            return

        # BOTAO ESQUERDO: EXECUTAR
        if Button.LEFT in botoes:

            # Evitar repeticao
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
                hub.display.number(numero_atual)
                return

            except Exception as erro:

                parar_todos()

                print("ERRO NA SAIDA:", numero_atual)
                print(erro)

                hub.display.number(numero_atual)
                return

        wait(10)


# ==========================================
# INICIAR PROGRAMA
# ==========================================

iniciar_controlador()
