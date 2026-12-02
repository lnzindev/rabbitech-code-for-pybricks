from math import pi

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Direction, Port, Stop
from pybricks.pupdevices import Motor
from pybricks.robotics import DriveBase
from pybricks.tools import StopWatch, wait
import memoria as memoria_store


# ==========================================
# CONFIGURACOES DO ROBO
# ==========================================

DIAMETRO_RODA = 56          # mm (roda EV3)
LARGURA_ROBO = 154          # mm entre as rodas

VELOCIDADE_ANDAR = 60       # % (igual a versao anterior)
VELOCIDADE_GIRAR = 78       # %
VELOCIDADE_GARRA = 300      # graus/s

ANGULO_GARRA_ABERTA = 90
ANGULO_GARRA_FECHADA = 90

TOLERANCIA_GIRO = 1.5       # erro maximo para o giro contar como OK
LIMITE_GIRO = 8000          # ms
TEMPO_COMPETICAO = 150000   # ms


# ==========================================
# VELOCIDADE E ACELERACAO (DRIVEBASE)
# ==========================================

FATOR_VELOCIDADE_UTIL = 0.78
VEL_GIRO_MAXIMA = 250       # graus/s do robo quando velocidade = 100%

ACEL_ANDAR = 800            # mm/s²
ACEL_GIRAR = 450            # graus/s²


# ==========================================
# PERFIS DE CARGA
# Multiplicadores sobre os valores de fabrica do Pybricks.
#   acel       -> aceleracao (menos = menos derrapagem)
#   vel_giro   -> velocidade de giro
#   kp/ki/kd   -> ganhos do controle de direcao
#   integral   -> forca extra contra o atrito parado
#   tolerancia -> menor = so termina o giro mais perto do alvo
#   travamento -> mais tempo antes de desistir quando trava
# ==========================================

PERFIL_PADRAO = "sem_garra"

PERFIS = {
    "sem_garra":    dict(acel=1.00, vel_giro=1.00, kp=1.00, ki=1.0, kd=1.00,
                         integral=1.0, tolerancia=1.0, travamento=1.0),
    "garra_media":  dict(acel=0.85, vel_giro=0.85, kp=1.20, ki=1.8, kd=1.10,
                         integral=1.5, tolerancia=0.7, travamento=1.5),
    "garra_pesada": dict(acel=0.70, vel_giro=0.75, kp=1.40, ki=2.5, kd=1.20,
                         integral=2.0, tolerancia=0.5, travamento=2.0),
}


# ==========================================
# AJUSTE FINO DO GIRO PELO GIROSCOPIO
# ==========================================

AJUSTE_GIRO = 0.5           # graus: erro que o ajuste fino tenta atingir
MAX_CORRECOES = 3
VEL_CORRECAO = 40           # graus/s (lento = sem passar do ponto)
ACEL_CORRECAO = 150         # graus/s²
VEL_CORRECAO_RODA = 150     # graus/s da roda no giro de uma roda


# ==========================================
# INICIALIZACAO
# ==========================================

hub = PrimeHub()


def conectar_motor(porta, nome, sentido=Direction.CLOCKWISE):
    try:
        return Motor(porta, sentido)
    except OSError:
        print("VERIFIQUE O MOTOR:", porta, nome)
        raise


mL = conectar_motor(Port.E, "TRACAO ESQUERDA", Direction.COUNTERCLOCKWISE)
mR = conectar_motor(Port.F, "TRACAO DIREITA")
garra_esq = conectar_motor(Port.C, "GARRA ESQUERDA")
garra_dir = conectar_motor(Port.D, "GARRA DIREITA")

hub.system.set_stop_button(None)

base = DriveBase(mL, mR, wheel_diameter=DIAMETRO_RODA, axle_track=LARGURA_ROBO)

while not hub.imu.ready():
    wait(10)
hub.imu.reset_heading(0)
base.use_gyro(True)

# Valores de fabrica do controle de direcao (os perfis escalam a partir deles)
try:
    _hc = base.heading_control
    _pid_fabrica = _hc.pid()
    _tol_fabrica = _hc.target_tolerances()
    _stall_fabrica = _hc.stall_tolerances()
except Exception as erro:
    print("NAO FOI POSSIVEL LER O CONTROLE DE DIRECAO:", erro)
    _pid_fabrica = None

memoria_frente, memoria_re, movimentos_concluidos, movimentos_falhos = (
    memoria_store.carregar(hub)
)

_relogio_rodada = None
_parada = False

# Direcao em que o robo DEVERIA estar (erros nao se acumulam)
alvo_heading = 0
_perfil_atual = None
_perfil_missao = PERFIL_PADRAO

GRAUS_PARA_MM = pi * DIAMETRO_RODA / 360
FATOR_PIVO = 2 * LARGURA_ROBO / DIAMETRO_RODA   # graus de roda por grau de giro


# ==========================================
# LIMITADORES
# ==========================================

def limitar(valor, minimo=-100, maximo=100):
    return max(minimo, min(maximo, valor))


def limite_velocidade_motores():
    try:
        limite_esquerdo = abs(int(mL.control.limits()[0]))
        limite_direito = abs(int(mR.control.limits()[0]))
        limite = min(limite_esquerdo, limite_direito)
        if limite > 0:
            return limite
    except Exception as erro:
        print("NAO FOI POSSIVEL LER LIMITE DOS MOTORES:", erro)
    return 1000


def _vel_andar_mm(percentual):
    percentual = limitar(abs(percentual), 10, 100)
    graus_s = limite_velocidade_motores() * FATOR_VELOCIDADE_UTIL * percentual / 100
    return int(graus_s * GRAUS_PARA_MM)


def _vel_girar(percentual, perfil):
    percentual = limitar(abs(percentual), 10, 100)
    return int(VEL_GIRO_MAXIMA * percentual / 100 * PERFIS[perfil]["vel_giro"])


# ==========================================
# COMPETICAO
# ==========================================

def iniciar_competicao():
    global _relogio_rodada, _parada

    hub.system.set_stop_button(None)
    _relogio_rodada = StopWatch()
    _parada = False
    zerar_direcao()
    return True


def solicitar_parada():
    global _parada
    _parada = True
    return True


def verificar_competicao():
    global _parada

    if not _parada and Button.CENTER in hub.buttons.pressed():
        print("PARADA PELO BOTAO CENTRAL")
        _parada = True

    if not _parada and _relogio_rodada is not None:
        if _relogio_rodada.time() >= TEMPO_COMPETICAO:
            print("TEMPO DA RODADA ESGOTADO")
            _parada = True

    return not _parada


def esperar(tempo):
    relogio = StopWatch()

    while relogio.time() < tempo:
        if not verificar_competicao():
            return False
        wait(min(10, max(1, int(tempo - relogio.time()))))

    return verificar_competicao()


def esperar_controlado(tempo):
    """Mesmo que esperar(): pausa respeitando botao central e tempo."""
    return esperar(tempo)


def esperar_imu():
    while not hub.imu.ready():
        if not esperar(10):
            return False
    return verificar_competicao()


def zerar_direcao():
    """Chame no inicio de cada saida, com o robo alinhado na base."""
    global alvo_heading

    base.stop()
    hub.imu.reset_heading(0)
    base.reset()
    alvo_heading = 0
    return True


# ==========================================
# PARADA DOS MOTORES
# ==========================================

def parar():
    try:
        mL.hold()
    finally:
        mR.hold()


def parar_garras():
    try:
        garra_esq.hold()
    finally:
        garra_dir.hold()
    return True


def parar_todos():
    ok = True

    for porta, motor in (
        (Port.E, mL),
        (Port.F, mR),
        (Port.C, garra_esq),
        (Port.D, garra_dir)
    ):
        try:
            motor.hold()
        except OSError as erro:
            print("ERRO AO PARAR MOTOR:", porta, erro)
            ok = False

    return ok


def parar_missao():
    solicitar_parada()
    return parar_todos()


def finalizar_competicao():
    global _relogio_rodada

    _relogio_rodada = None

    try:
        return parar_todos()
    finally:
        hub.system.set_stop_button(Button.CENTER)


# ==========================================
# REGISTRO DE MOVIMENTOS
# ==========================================

def registrar_movimento(ok):
    global movimentos_concluidos, movimentos_falhos

    if ok:
        movimentos_concluidos = min(65535, movimentos_concluidos + 1)
    else:
        movimentos_falhos = min(65535, movimentos_falhos + 1)

    memoria_store.salvar(
        hub,
        memoria_frente,
        memoria_re,
        movimentos_concluidos,
        movimentos_falhos
    )

    return ok


# ==========================================
# PERFIS DE CARGA
# ==========================================

def usar_perfil(nome):
    """Use no topo da saida: usar_perfil("garra_pesada")."""
    global _perfil_missao

    if nome not in PERFIS:
        print("PERFIL DESCONHECIDO:", nome)
        return False

    _perfil_missao = nome
    return True


def _aplicar_perfil(perfil):
    global _perfil_atual

    nome = perfil if perfil is not None else _perfil_missao

    if nome == _perfil_atual or _pid_fabrica is None:
        return nome

    p = PERFIS[nome]
    kp, ki, kd = _pid_fabrica[0], _pid_fabrica[1], _pid_fabrica[2]
    taxa = _pid_fabrica[-1]
    tol_vel, tol_pos = _tol_fabrica
    st_vel, st_tempo = _stall_fabrica

    try:
        # O Pybricks so aceita mudar o PID com o controle parado
        base.stop()
        hc = base.heading_control
        hc.pid(kp=int(kp * p["kp"]), ki=int(ki * p["ki"]),
               kd=int(kd * p["kd"]), integral_rate=int(taxa * p["integral"]))
        hc.target_tolerances(speed=tol_vel,
                             position=max(1, int(tol_pos * p["tolerancia"])))
        hc.stall_tolerances(speed=st_vel,
                            time=int(st_tempo * p["travamento"]))
        _perfil_atual = nome
        print("PERFIL:", nome)
    except Exception as erro:
        print("ERRO AO APLICAR PERFIL:", nome, erro)

    return nome


# ==========================================
# ACOMPANHAR MOVIMENTO (BOTAO, TEMPO, TRAVAMENTO)
# ==========================================

def _acompanhar(terminou, travou, prazo):
    relogio = StopWatch()
    travado_desde = None

    while not terminou():
        if not verificar_competicao():
            return False

        agora = relogio.time()

        if travou():
            if travado_desde is None:
                travado_desde = agora
            elif agora - travado_desde > 1000:
                print("ROBO TRAVADO. CARGA E/F:", mL.load(), mR.load())
                return False
        else:
            travado_desde = None

        if agora >= prazo:
            print("TEMPO LIMITE DO MOVIMENTO")
            return False

        wait(10)

    return True


# ==========================================
# GARRAS
# ==========================================

def mover_motor(motor, angulo, velocidade):
    if not verificar_competicao():
        return False

    porta = "C (esquerda)" if motor is garra_esq else "D (direita)"
    velocidade = max(1, abs(velocidade))
    inicio = motor.angle()
    tolerancia = min(4, abs(angulo) * 0.10)
    prazo = 2500 + int(abs(angulo) / velocidade * 2000)
    relogio = StopWatch()

    melhor_erro = abs(angulo)
    ultimo_avanco = 0
    dentro_desde = None

    print("GARRA", porta, "ALVO:", angulo)

    try:
        motor.run_angle(velocidade, angulo, then=Stop.HOLD, wait=False)

        while verificar_competicao():
            agora = relogio.time()
            real = motor.angle() - inicio
            erro = abs(angulo - real)

            if erro <= tolerancia:
                if dentro_desde is None:
                    dentro_desde = agora
                if motor.done() or agora - dentro_desde >= 100:
                    print("GARRA", porta, "CONCLUIDA. REAL:", real)
                    return True
            else:
                dentro_desde = None

            if melhor_erro - erro >= 1:
                melhor_erro = erro
                ultimo_avanco = agora

            if agora - ultimo_avanco >= 1500 or agora >= prazo:
                print("GARRA", porta, "ALVO:", angulo, "REAL:", real)
                print("GARRA FORA DO ALVO. VERIFIQUE O CURSO E O SENTIDO.")
                return False

            wait(10)

        return False

    finally:
        motor.hold()


def garra_esquerda(angulo, velocidade=None):
    if velocidade is None:
        velocidade = VELOCIDADE_GARRA
    return mover_motor(garra_esq, angulo, velocidade)


def garra_direita(angulo, velocidade=None):
    if velocidade is None:
        velocidade = VELOCIDADE_GARRA
    return mover_motor(garra_dir, angulo, velocidade)


def abrir_garras():
    return garra_esquerda(-ANGULO_GARRA_ABERTA) and garra_direita(
        ANGULO_GARRA_ABERTA
    )


def fechar_garras():
    return garra_esquerda(ANGULO_GARRA_FECHADA) and garra_direita(
        -ANGULO_GARRA_FECHADA
    )


# ==========================================
# ANDAR (DRIVEBASE + GIROSCOPIO + PERFIL)
# ==========================================

def andar(distancia_mm, velocidade=None, perfil=None):
    if velocidade is None:
        velocidade = VELOCIDADE_ANDAR

    if not esperar_imu():
        return False

    if distancia_mm == 0:
        return True

    nome = _aplicar_perfil(perfil)
    vel = _vel_andar_mm(velocidade)

    base.settings(
        straight_speed=vel,
        straight_acceleration=int(ACEL_ANDAR * PERFIS[nome]["acel"])
    )

    prazo = max(8000, int(abs(distancia_mm) / max(1, vel) * 2000) + 2000)

    base.straight(distancia_mm, then=Stop.HOLD, wait=False)
    ok = _acompanhar(base.done, base.stalled, prazo)

    if not ok:
        parar()
        if verificar_competicao():
            print("FALHA AO ANDAR:", distancia_mm)

    if not verificar_competicao():
        return False

    return registrar_movimento(ok)


# ==========================================
# GIROS (DRIVEBASE + AJUSTE FINO PELA IMU)
# ==========================================

def _fechar_giro(angulo):
    real = hub.imu.heading()
    erro = alvo_heading - real

    print("GIRO:", angulo, "ALVO:", alvo_heading,
          "REAL:", real, "ERRO FINAL:", erro)

    if abs(erro) <= TOLERANCIA_GIRO:
        return registrar_movimento(True)

    print("GIRO FORA DA TOLERANCIA")
    return registrar_movimento(False)


def girar(angulo, velocidade=None, perfil=None):
    global alvo_heading

    if velocidade is None:
        velocidade = VELOCIDADE_GIRAR

    if not esperar_imu():
        return False

    nome = _aplicar_perfil(perfil)
    alvo_heading += angulo

    # 1) Giro principal ate o alvo absoluto
    base.settings(
        turn_rate=_vel_girar(velocidade, nome),
        turn_acceleration=int(ACEL_GIRAR * PERFIS[nome]["acel"])
    )
    base.turn(alvo_heading - hub.imu.heading(), then=Stop.HOLD, wait=False)
    _acompanhar(base.done, base.stalled, LIMITE_GIRO)

    if not esperar(80):
        parar()
        return False

    # 2) Ajuste fino lento medido pelo giroscopio
    base.settings(turn_rate=VEL_CORRECAO, turn_acceleration=ACEL_CORRECAO)

    for _ in range(MAX_CORRECOES):
        erro = alvo_heading - hub.imu.heading()
        if abs(erro) <= AJUSTE_GIRO:
            break

        print("CORRIGINDO GIRO. ERRO:", erro)
        base.turn(erro, then=Stop.HOLD, wait=False)
        _acompanhar(base.done, base.stalled, 1500)

        if not esperar(60):
            parar()
            return False

    return _fechar_giro(angulo)


def girar_roda(angulo, velocidade=None, perfil=None):
    """Giro usando so uma roda (pivo). Positivo = direita (roda E anda)."""
    global alvo_heading

    if velocidade is None:
        velocidade = VELOCIDADE_GIRAR

    if not esperar_imu():
        return False

    nome = perfil if perfil is not None else _perfil_missao

    # Roda que anda e sentido: roda E para frente vira a direita,
    # roda D para frente vira a esquerda.
    if angulo > 0:
        motor, parada, sinal = mL, mR, 1
    else:
        motor, parada, sinal = mR, mL, -1

    base.stop()
    parada.hold()
    alvo_heading += angulo

    vel_roda = int(min(800, _vel_girar(velocidade, nome) * FATOR_PIVO))

    def mover(erro, vel):
        motor.run_angle(vel, erro * FATOR_PIVO * sinal,
                        then=Stop.HOLD, wait=False)
        _acompanhar(motor.done, motor.stalled, 3000)

    try:
        mover(alvo_heading - hub.imu.heading(), vel_roda)
        if not esperar(80):
            return False

        for _ in range(MAX_CORRECOES):
            erro = alvo_heading - hub.imu.heading()
            if abs(erro) <= AJUSTE_GIRO:
                break

            print("CORRIGINDO GIRO DE RODA. ERRO:", erro)
            mover(erro, VEL_CORRECAO_RODA)

            if not esperar(60):
                return False
    finally:
        parar()

    return _fechar_giro(angulo)


# ==========================================
# GIRO EM CURVA (ARCO)
# ==========================================
#   girar_curva(angulo, raio, velocidade)
#
#   angulo -> quanto o robo vira no total (graus)
#             positivo = direita, negativo = esquerda (igual ao girar)
#   raio   -> quao aberta e a curva (mm, medido no centro do robo)
#             positivo = curva andando para FRENTE
#             negativo = curva andando de RE
#             0        = vira no proprio eixo (chama o girar normal)
#   velocidade -> 10 a 100 (%), igual ao andar
#
#   Exemplos:
#     girar_curva(90, 200)        # curva aberta para a direita
#     girar_curva(-45, 120, 40)   # curva fechada para a esquerda, devagar
#     girar_curva(90, -200)       # de re, nariz termina virado a direita
# ==========================================

def girar_curva(angulo, raio, velocidade=None, perfil=None):
    global alvo_heading

    if raio == 0:
        return girar(angulo, velocidade, perfil)

    if angulo == 0:
        return True

    if velocidade is None:
        velocidade = VELOCIDADE_ANDAR

    if not esperar_imu():
        return False

    nome = _aplicar_perfil(perfil)
    alvo_heading += angulo

    # Traduz para o arc() do Pybricks 3.6:
    #   raio do arc  -> positivo = circulo a direita
    #   angulo do arc -> positivo = frente, negativo = re
    sentido = 1 if raio > 0 else -1
    lado = 1 if angulo > 0 else -1
    raio_arc = lado * sentido * abs(raio)
    angulo_arc = sentido * abs(angulo)

    vel = _vel_andar_mm(velocidade)
    base.settings(
        straight_speed=vel,
        straight_acceleration=int(ACEL_ANDAR * PERFIS[nome]["acel"]),
        turn_rate=_vel_girar(velocidade, nome),
        turn_acceleration=int(ACEL_GIRAR * PERFIS[nome]["acel"])
    )

    comprimento = abs(raio) * abs(angulo) * pi / 180
    prazo = max(LIMITE_GIRO, int(comprimento / max(1, vel) * 2000) + 2000)

    # 1) Curva principal
    try:
        base.arc(raio_arc, angle=angulo_arc, then=Stop.HOLD, wait=False)
    except AttributeError:
        print("ESTE FIRMWARE NAO TEM base.arc(). ATUALIZE PARA PYBRICKS 3.6")
        alvo_heading -= angulo
        return False

    ok = _acompanhar(base.done, base.stalled, prazo)

    if not ok:
        parar()
        if verificar_competicao():
            print("FALHA NA CURVA:", angulo, "RAIO:", raio)
            _fechar_giro(angulo)
        return False

    if not esperar(80):
        parar()
        return False

    # 2) Ajuste fino lento pela IMU (mesmo do girar)
    base.settings(turn_rate=VEL_CORRECAO, turn_acceleration=ACEL_CORRECAO)

    for _ in range(MAX_CORRECOES):
        erro = alvo_heading - hub.imu.heading()
        if abs(erro) <= AJUSTE_GIRO:
            break

        print("CORRIGINDO CURVA. ERRO:", erro)
        base.turn(erro, then=Stop.HOLD, wait=False)
        _acompanhar(base.done, base.stalled, 1500)

        if not esperar(60):
            parar()
            return False

    return _fechar_giro(angulo)


# ==========================================
# APRENDIZADO
# ==========================================

def mostrar_aprendizado():
    print("RABBITECH AUTOPILOT V4.0")
    print("PERFIL ATUAL:", _perfil_atual)
    print("DIRECAO ALVO:", alvo_heading, "REAL:", hub.imu.heading())
    print("MOVIMENTOS OK:", movimentos_concluidos)
    print("MOVIMENTOS COM ERRO:", movimentos_falhos)