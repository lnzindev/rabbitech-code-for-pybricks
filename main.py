# ==========================================================
# RABBITECH - MAIN
# Pybricks MicroPython 3.6.1
#
# TRACAO: MOTORES E/F
# GARRAS: MOTORES C/D
#
# ANDAR (distancia em mm):
# andar(750, 0, 50, 80, 30, 100, 50)
#
# GIROS (velocidades em % de potencia):
# direita(90, 60, 80, 60, 20, 30)
# esquerda(90, 60, 80, 60, 20, 30)
#
# GARRAS (velocidade em graus/segundo):
# subir_garra_esquerda(190, 300)
#
# BOTOES:
# DIREITO = executar saida selecionada
# ESQUERDO = selecionar manualmente a proxima saida
# CENTRAL = parada de emergencia
#
# ORDEM: saida_teste, saida_1, ..., saida_8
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
TOLERANCIA_FINAL_GIRO = 15f.0
TIMEOUT_GIRO = 3000#segundo

# Protecao contra movimento que nao termina
TIMEOUT_ANDAR_MINIMO = 5000
TIMEOUT_ANDAR_POR_MM = 20

# Protecao contra garra presa
TIMEOUT_GARRA_MINIMO = 5000

# Orientacao acumulada do robo durante a missao.
# Considera que o robo inicia apontado para 0 graus.
ORIENTACAO_ROBO = 0.0
TOLERANCIA_ALINHAMENTO = 3.0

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
    """Para todos os motores e interrompe a missao pelo botao central."""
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

    # Uma rampa que comeca ou termina em zero pode deixar o motor
    # sem potencia suficiente para sair da inercia ou concluir o percurso.
    if ramp_up_deg > 0 and start_speed <= 0:
        raise ValueError("start_speed deve ser maior que zero quando ha rampa de subida")

    if ramp_down_deg > 0 and end_speed <= 0:
        raise ValueError("end_speed deve ser maior que zero quando ha rampa de descida")


def esperar_imu():
    while not hub.imu.ready():
        verificar_parada()
        wait(10)


def stop_robot():
    """Para somente os motores de tracao."""
    mL.hold()
    mR.hold()


def parar_todos():
    """Para os motores de tracao e os dois motores das garras."""
    mL.hold()
    mR.hold()
    garra_esquerda.hold()
    garra_direita.hold()


def esperar(tempo):
    """Espera em milissegundos sem deixar de verificar a emergencia."""
    relogio = StopWatch()
    while relogio.time() < tempo:
        verificar_parada()
        wait(10)


def esperar_controlador(tempo):
    """Pausa do controlador; retorna False se houver parada central."""
    relogio = StopWatch()
    while relogio.time() < tempo:
        if Button.CENTER in hub.buttons.pressed():
            parar_todos()
            return False
        wait(10)
    return True


def erro_angular(alvo, atual):
    erro = (alvo - atual + 180) % 360 - 180
    if erro == -180 and alvo - atual > 0:
        erro = 180
    return erro


def get_ramp_speed(current, total, start_sp, target_sp,
                   end_sp, up_deg, down_deg):
    """Perfil de aceleracao e desaceleracao do codigo original."""
    current = max(0, current)
    remaining = max(0, total - current)

    # Calcula separadamente as rampas para que ambas funcionem
    # mesmo quando o percurso e curto e as rampas se sobrepoem.
    velocidade_subida = target_sp
    velocidade_descida = target_sp

    if up_deg > 0 and current < up_deg:
        progresso = current / up_deg
        velocidade_subida = start_sp + (target_sp - start_sp) * progresso

    if down_deg > 0 and remaining < down_deg:
        progresso = remaining / down_deg
        velocidade_descida = end_sp + (target_sp - end_sp) * progresso

    return limitar(min(velocidade_subida, velocidade_descida), 0, 100)


def mostrar_angulo(angulo):
    """Mostra o angulo real completo na matriz, inclusive -90 e 180."""
    texto = str(int(round(angulo)))
    hub.display.text(texto, on=400, off=80)


# ==========================================================
# 5. ANDAR COM DISTANCIA EM MILIMETROS
# ==========================================================
#
# andar(distancia_mm, target_angle, start_speed, target_speed,
#       end_speed, ramp_up_deg, ramp_down_deg)
#
# Exemplo:
# andar(750, 0, 50, 80, 30, 100, 50)
#
# distancia_mm: distancia em milimetros.
# target_angle: direcao desejada relativa ao heading zerado no inicio.
# velocidades: porcentagem de potencia dos motores (0 a 100).
# rampas: graus de rotacao dos motores.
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

    # Converte a distancia em mm para graus de rotacao do motor.
    alvo_motor = (
        abs(distancia_mm) * 360
        / (3.14159265 * DIAMETRO_RODA)
    )

    stop_robot()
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

        atual = (abs(mL.angle()) + abs(mR.angle())) / 2
        restante = alvo_motor - atual

        if restante <= 0:
            break

        if relogio.time() > timeout_andar:
            stop_robot()
            raise RuntimeError("TEMPO LIMITE EXCEDIDO AO ANDAR")

        velocidade_atual = get_ramp_speed(
            atual,
            alvo_motor,
            start_speed,
            target_speed,
            end_speed,
            ramp_up_deg,
            ramp_down_deg
        )

        # Controle PD original: a correcao e somada/subtraida
        # depois de aplicar o sentido, como no codigo antigo.
        erro = erro_angular(target_angle, hub.imu.heading())
        correcao = (
            erro * KP_G
            + (erro - ultimo_erro) * KD_G
        )

        potencia_base = sentido * velocidade_atual
        potencia_esq = limitar(potencia_base + correcao)
        potencia_dir = limitar(potencia_base - correcao)

        mL.dc(int(round(potencia_esq)))
        mR.dc(int(round(potencia_dir)))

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
# Velocidades: porcentagem de potencia (0 a 100).
# Rampas: graus de giro medidos pelo giroscopio.
# ==========================================================

def executar_giro(angle, start_speed, target_speed, end_speed,
                  ramp_up_deg, ramp_down_deg, uma_roda=False,
                  timeout=TIMEOUT_GIRO):

    global ORIENTACAO_ROBO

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
    wait(30)
    hub.imu.reset_heading(0)
    wait(20)

    relogio = StopWatch()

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

        potencia = (
            erro * KP_T
            + (erro - ultimo_erro) * KD_T
        )

        potencia = max(
            -velocidade_atual,
            min(velocidade_atual, potencia)
        )

        # Potencia minima limitada pela rampa atual.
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
        elif angle > 0:
            mL.dc(saida)
        else:
            mR.dc(-saida)

        ultimo_erro = erro
        wait(5)

    stop_robot()
    wait(50)

    angulo_real = hub.imu.heading()

    # Atualiza a orientacao acumulada antes de validar o giro.
    # Assim, mesmo que o giro fique alguns graus fora do alvo,
    # o proximo comando sabe quanto o robo realmente girou.
    ORIENTACAO_ROBO = (ORIENTACAO_ROBO + angulo_real) % 360

    erro_final = abs(erro_angular(angle, angulo_real))

    print("ANGULO PROGRAMADO:", angle)
    print("ANGULO REAL:", round(angulo_real, 1))
    mostrar_angulo(angulo_real)

    if relogio.time() >= timeout and erro_final > TOLERANCIA_FINAL_GIRO:
        raise RuntimeError("TEMPO LIMITE DO GIRO EXCEDIDO: " + str(round(erro_final, 1)))

    if erro_final > TOLERANCIA_FINAL_GIRO:
        raise RuntimeError(
            "GIRO FORA DA TOLERANCIA: "
            + str(round(erro_final, 1))
        )

    return True


# ==========================================================
# 7. COMANDOS DE GIRO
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
# 8. ALINHAR EM 90 GRAUS E ANDAR DE RE
# ==========================================================
# Se o robo ja estiver em 90 graus (tolerancia de 2 graus),
# vai diretamente de re. Caso contrario, gira ate 90 e depois recua.
# Exemplo na missao:
# alinhar_90_e_dar_re(200, 50, 80, 30, 100, 50)
# O primeiro valor e a distancia de re em milimetros.
# ==========================================================

def alinhar_90_e_dar_re(distancia_mm,
                        start_speed, target_speed, end_speed,
                        ramp_up_deg, ramp_down_deg,
                        giro_start_speed=60,
                        giro_target_speed=80,
                        giro_end_speed=60,
                        giro_ramp_up_deg=20,
                        giro_ramp_down_deg=30):

    verificar_parada()

    erro = erro_angular(90, ORIENTACAO_ROBO)

    if abs(erro) > TOLERANCIA_ALINHAMENTO:
        executar_giro(
            erro,
            giro_start_speed,
            giro_target_speed,
            giro_end_speed,
            giro_ramp_up_deg,
            giro_ramp_down_deg,
            False
        )

    # Distancia negativa faz o robo andar para tras.
    return andar(
        -abs(distancia_mm),
        0,
        start_speed,
        target_speed,
        end_speed,
        ramp_up_deg,
        ramp_down_deg
    )


# ==========================================================
# 9. GARRAS
# ==========================================================

def mover_garra(motor, angulo, velocidade):
    verificar_parada()

    if velocidade <= 0:
        raise ValueError("A velocidade da garra deve ser maior que zero")

    motor.run_angle(velocidade, angulo, wait=False)

    timeout = max(
        TIMEOUT_GARRA_MINIMO,
        int(abs(angulo) / velocidade * 3000 + 2000)
    )
    relogio = StopWatch()

    while not motor.done():
        verificar_parada()
        if relogio.time() > timeout:
            parar_todos()
            raise RuntimeError("TEMPO LIMITE EXCEDIDO NA GARRA")
        wait(10)

    return True


def mover_duas_garras(angulo_esq, angulo_dir, velocidade):
    verificar_parada()

    if velocidade <= 0:
        raise ValueError("A velocidade das garras deve ser maior que zero")

    garra_esquerda.run_angle(velocidade, angulo_esq, wait=False)
    garra_direita.run_angle(velocidade, angulo_dir, wait=False)

    maior_angulo = max(abs(angulo_esq), abs(angulo_dir))
    timeout = max(
        TIMEOUT_GARRA_MINIMO,
        int(maior_angulo / velocidade * 3000 + 2000)
    )
    relogio = StopWatch()

    while not garra_esquerda.done() or not garra_direita.done():
        verificar_parada()
        if relogio.time() > timeout:
            parar_todos()
            raise RuntimeError("TEMPO LIMITE EXCEDIDO NAS GARRAS")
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


# Compatibilidade com missoes antigas que ainda chamam andar_reto().
# O primeiro parametro tambem e interpretado em milimetros.
def andar_reto(distancia_mm, target_angle, start_speed, target_speed,
               end_speed, ramp_up_deg, ramp_down_deg):
    return andar(
        distancia_mm, target_angle, start_speed, target_speed,
        end_speed, ramp_up_deg, ramp_down_deg
    )


# ==========================================================
# 9. CONTROLADOR SEQUENCIAL
#
# ORDEM:
# 1 - saida_teste
# 2 - saida_1
# 3 - saida_2
# ...
# 9 - saida_8
#
# BOTAO ESQUERDO: seleciona manualmente a proxima saida.
# BOTAO DIREITO: executa a saida selecionada.
# BOTAO CENTRAL: para todos os motores e encerra.
# Ao concluir com sucesso, avanca automaticamente.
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
            saida_teste,
            saida_1,
            saida_2,
            saida_3,
            saida_4,
            saida_5,
            saida_6,
            saida_7,
            saida_8
        ]
    except Exception as erro:
        parar_todos()
        print("ERRO AO IMPORTAR MISSOES:", erro)
        return

    comandos = {
        "andar": andar,
        "andar_reto": andar_reto,
        "giro": giro,
        "giro_com_uma_roda": giro_com_uma_roda,
        "direita": direita,
        "esquerda": esquerda,
        "direita_uma_roda": direita_uma_roda,
        "esquerda_uma_roda": esquerda_uma_roda,
        "alinhar_90_e_dar_re": alinhar_90_e_dar_re,
        "subir_garra": subir_garra,
        "descer_garra": descer_garra,
        "subir_garra_esquerda": subir_garra_esquerda,
        "descer_garra_esquerda": descer_garra_esquerda,
        "subir_garra_direita": subir_garra_direita,
        "descer_garra_direita": descer_garra_direita,
        "esperar": esperar,
        "wait": esperar,
        "stop_robot": stop_robot,
        "parar_todos": parar_todos,
        "verificar_parada": verificar_parada,
        "esperar_imu": esperar_imu
    }

    # Disponibiliza os comandos da main nos modulos das missoes.
    for programa in SAIDAS:
        for nome, funcao in comandos.items():
            setattr(programa, nome, funcao)

    # Confere se todas as missoes possuem executar().
    for numero, programa in enumerate(SAIDAS):
        if not callable(getattr(programa, "executar", None)):
            parar_todos()
            print("SAIDA SEM executar():", numero + 1)
            return

    selecionada = 0

    try:
        esperar_imu()
    except ParadaEmergencia:
        parar_todos()
        return

    # Aguarda os botoes serem soltos antes de iniciar o menu.
    while hub.buttons.pressed():
        if Button.CENTER in hub.buttons.pressed():
            parar_todos()
            return
        wait(20)

    print("RABBITECH PRONTO")
    print("PRIMEIRA MISSAO: SAIDA TESTE")
    print("DIREITO: EXECUTAR | ESQUERDO: SELECIONAR | CENTRAL: PARAR")

    while True:
        # No Hub aparece somente o numero da missao selecionada.
        # 1 = teste; 2 = saida_1; ...; 9 = saida_8.
        hub.display.number(selecionada + 1)
        botoes = hub.buttons.pressed()

        # Botao central: parada de emergencia, sem mensagem no Hub.
        if Button.CENTER in botoes:
            parar_todos()
            print("PARADA DE EMERGENCIA")
            return

        # Botao esquerdo: seleciona manualmente a proxima missao.
        if Button.LEFT in botoes:
            while Button.LEFT in hub.buttons.pressed():
                if Button.CENTER in hub.buttons.pressed():
                    parar_todos()
                    return
                wait(10)

            selecionada = (selecionada + 1) % len(SAIDAS)
            wait(150)
            continue

        # Botao direito: executa a missao selecionada.
        if Button.RIGHT in botoes:
            while Button.RIGHT in hub.buttons.pressed():
                if Button.CENTER in hub.buttons.pressed():
                    parar_todos()
                    return
                wait(10)

            numero_atual = selecionada + 1

            try:
                if selecionada == 0:
                    print("EXECUTANDO: SAIDA TESTE")
                else:
                    print("EXECUTANDO SAIDA:", selecionada)

                # Nao escreve RUN: o Hub continua mostrando o numero da missao.
                resultado = SAIDAS[selecionada].executar()

                verificar_parada()
                parar_todos()

                if resultado is False:
                    print("FALHA NA MISSAO:", numero_atual)
                    # Mantem a missao selecionada para nova tentativa.
                    if not esperar_controlador(700):
                        return
                else:
                    print("MISSAO CONCLUIDA:", numero_atual)

                    if selecionada < len(SAIDAS) - 1:
                        selecionada += 1
                        print("PROXIMA MISSAO:", selecionada + 1)
                    else:
                        print("TODAS AS MISSOES CONCLUIDAS")
                        return

                    if not esperar_controlador(500):
                        return

            except ParadaEmergencia:
                parar_todos()
                print("PARADA DE EMERGENCIA")
                return

            except Exception as erro:
                parar_todos()
                print("ERRO NA MISSAO:", numero_atual)
                print(erro)
                # Mantem a mesma missao selecionada para nova tentativa.
                if not esperar_controlador(700):
                    return

        wait(10)


# ==========================================================
# INICIAR SOMENTE QUANDO MAIN.PY FOR EXECUTADA
# ==========================================================

if __name__ == "__main__":
    iniciar_controlador()
