from base import parar

def executar():
    print("SAIDA 8 NAO CONFIGURADA")
    print("Nenhuma rota foi cadastrada para esta saida.")
    parar()
    return False


# Apertou "Run" com este arquivo aberto? Roda o controlador (main).
if __name__ == "__main__":
    import main
