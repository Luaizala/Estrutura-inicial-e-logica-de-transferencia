# sistema_pagamentos.py

# Importa a classe principal do framework web Flask.
from flask import Flask, request, jsonify, render_template 
# Importa o módulo 'requests' para fazer chamadas a serviços da internet (APIs externas).
import requests 
# Importa a extensão SQLAlchemy para facilitar o uso do banco de dados no Flask.
from flask_sqlalchemy import SQLAlchemy 
# Importa o módulo 'time' para usar a função sleep (pausa) no modo de teste.
import time 

# Cria a instância principal da nossa aplicação Flask. 'app' é a nossa aplicação web.
app = Flask(__name__)
# Configura onde o banco de dados será salvo. 'sqlite:///payments.db' cria um arquivo local.
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///payments.db'
# Desliga um recurso que notifica a cada mudança no banco, economizando recursos.
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False 

# Cria o objeto 'db' que irá gerenciar o banco de dados dentro da aplicação.
db = SQLAlchemy(app) 

# --- SERVIÇOS EXTERNOS (URLs de Simulação) ---
# URL simulada (Mocky) que usamos para checar se a transação pode ser feita.
URL_AUTORIZADOR = "https://run.mocky.io/v3/8fafddc9-a1b8-4c3e-b8dd-9d413e110825"
# URL simulada (Mocky) para enviar notificações aos usuários.
URL_NOTIFICADOR = "https://run.mocky.io/v3/54dc2cf1-3add-45b5-b5a5-cd7e27f1295c"

# VARIÁVEL DE TESTE: 
# Mantida como True para pular a chamada de rede ao Mocky e evitar o erro 503 no meu PC.
TEST_MODE_SKIP_AUTH = True
# --- MODELO DE DADOS (USER) ---
# Define a estrutura (tabela) dos usuários no banco de dados.
class User(db.Model):
    # Coluna ID: É a chave única de cada usuário, se auto-incrementa.
    id = db.Column(db.Integer, primary_key=True) 
    # Coluna Nome: Uma string de até 100 caracteres, obrigatória.
    nome = db.Column(db.String(100), nullable=False) 
    # Coluna Email: Uma string, deve ser única para cada usuário e obrigatória.
    email= db.Column(db.String(120), unique=True, nullable=False) 
    # Coluna Tipo: Diz se o usuário é 'comum' ou 'lojista', obrigatória.
    tipo = db.Column(db.String(20), nullable=False) 
    # Coluna Saldo: Guardamos o valor em números inteiros (centavos) para evitar erros de ponto flutuante. Começa em 0.
    saldo = db.Column(db.Integer, default=0) 

# Bloco para configurar e inicializar o banco de dados.
with app.app_context(): 
    # Cria todas as tabelas (neste caso, a tabela User) se elas não existirem.
    db.create_all() 

# --- FUNÇÕES AUXILIARES (LÓGICA DE NEGÓCIO) ---

def converter_para_centavos(valor_em_reais):
    """Converte Reais (float) para centavos (int) de forma segura."""
    # Multiplica o valor por 100, arredonda e converte para um número inteiro.
    return int(round(valor_em_reais * 100))

def converter_para_reais(valor_em_centavos):
    """Converte centavos (int) para Reais (float) para exibição."""
    # Divide o valor inteiro por 100.0 para obter o formato em Reais.
    return valor_em_centavos / 100.0 

def notificar_usuario(email, mensagem):
    """Simula o envio de notificação via serviço externo."""
    try:
        # Tenta enviar a requisição POST para o serviço de notificação simulado.
        response = requests.post(URL_NOTIFICADOR, json={"email": email, "mensagem": mensagem}, timeout=5) 
        # Retorna True se a resposta for 200 (sucesso).
        return response.status_code == 200 
    except requests.exceptions.RequestException:
        # Se a rede falhar, imprime uma mensagem de erro no console e retorna False.
        print(f"❌ Falha de conexão ao notificar {email}")
        return False

# --- ROTAS DA API (Backend) ---

@app.route('/usuarios', methods=['POST']) # Define a rota /usuarios que recebe dados via método POST (criar).
def criar_usuario():
    dados = request.json # Pega os dados JSON que vieram na requisição.
    # Verifica se os campos essenciais estão no JSON.
    if not all(k in dados for k in ('nome', 'email', 'tipo')):
        # Se faltar, retorna um erro 400 (Bad Request/Requisição Inválida).
        return jsonify({"erro": "Campos 'nome', 'email' e 'tipo' são obrigatórios."}), 400
    
    # Cria um novo objeto User no Python com os dados recebidos.
    novo_usuario = User(nome=dados.get('nome'), email=dados.get('email'), tipo=dados.get('tipo'))
    db.session.add(novo_usuario) # Adiciona o novo usuário para ser salvo.
    db.session.commit() # Salva o novo usuário de fato no banco.
    # Retorna uma mensagem de sucesso com o ID e status 201 (Created/Criado).
    return jsonify({"mensagem": "Usuário criado com sucesso!", "id": novo_usuario.id}), 201 

@app.route("/usuarios", methods=["GET"]) # Define a rota /usuarios que usa o método GET (listar todos).
def listar_usuarios():
    usuarios = db.session.execute(db.select(User)).scalars().all() # Busca todos os usuários do banco.
    lista_formatada = [] # Lista para guardar os dados prontos para enviar.
    for u in usuarios:
        # Para cada usuário, formata os dados para o JSON de resposta.
        lista_formatada.append({
            "id": u.id, 
            "nome": u.nome, 
            "email": u.email, 
            "tipo": u.tipo, 
            "saldo": converter_para_reais(u.saldo) # Converte de centavos para Reais para a exibição.
        }) 
    # Retorna a lista de usuários em JSON.
    return jsonify({"usuarios": lista_formatada}) 

@app.route("/usuarios/<int:id_usuario>", methods=["GET"]) # Rota para buscar um usuário específico usando o ID na URL.
def obter_usuario(id_usuario):
    usuario = db.session.get(User, id_usuario) # Busca o usuário pelo ID. Método moderno.
    if usuario is None:
        # Se não achar o usuário, retorna 404 (Not Found/Não Encontrado).
        return jsonify({"erro": "Usuário não encontrado"}), 404
        
    # Retorna todos os dados do usuário encontrado.
    return jsonify({
        "id": usuario.id, 
        "nome": usuario.nome,
        "email": usuario.email, 
        "tipo": usuario.tipo,
        "saldo": converter_para_reais(usuario.saldo) 
    })

# --- ROTA DE DEPÓSITO (POST) ---
@app.route("/depositar", methods=["POST"]) # Rota para realizar um depósito.
def realizar_deposito():
    dados = request.json 
    id_usuario = dados.get("id_usuario") # ID de quem vai receber o depósito.
    valor_em_reais = float(dados.get("valor", 0)) # Valor do depósito.

    valor_em_centavos = converter_para_centavos(valor_em_reais) # Converte para centavos.

    # Validação: Checa se o valor é maior que zero.
    if valor_em_centavos <= 0:
        return jsonify({"erro": "O valor do depósito deve ser maior que zero."}), 400

    usuario = db.session.get(User, id_usuario) # Busca o usuário.
    
    # Validação: Checa se o usuário existe.
    if usuario is None:
        return jsonify({"erro": "Usuário não encontrado"}), 404

    usuario.saldo += valor_em_centavos # Adiciona o valor ao saldo do usuário.
    db.session.commit() # Confirma a mudança no banco.
    
    notificar_usuario(usuario.email, f"Depósito de R$ {valor_em_reais:.2f} realizado.") # Envia notificação.

    # Retorna sucesso.
    return jsonify({
        "mensagem": "Depósito realizado com sucesso!",
        "usuario": usuario.nome,
        "novo_saldo": converter_para_reais(usuario.saldo)
    })

# --- ROTA DE TRANSFERÊNCIA (POST) ---
@app.route("/transacoes", methods=["POST"]) # Rota principal para realizar a transação.
def realizar_transferencia():
    dados = request.json
    id_pagador = dados.get("id_pagador") # Quem está enviando.
    id_recebedor = dados.get("id_recebedor") # Quem está recebendo.
    valor_em_reais = float(dados.get("valor", 0))

    valor_em_centavos = converter_para_centavos(valor_em_reais)

    # 1. VALIDAÇÃO BÁSICA: Valor da transação deve ser positivo.
    if valor_em_centavos <= 0:
        return jsonify({"erro": "O valor da transferência deve ser maior que zero."}), 400

    pagador = db.session.get(User, id_pagador)
    recebedor = db.session.get(User, id_recebedor)

    # 2. VALIDAÇÃO DE EXISTÊNCIA: Pagador e Recebedor devem existir.
    if pagador is None or recebedor is None:
        return jsonify({"erro": "Pagador ou Recebedor não encontrado"}), 404
    
    # 3. REGRA DE NEGÓCIO: Lojista NÃO pode enviar dinheiro (apenas receber).
    if pagador.tipo == "lojista": 
        return jsonify({"erro": "Lojistas não podem realizar transferências"}), 403 # 403: Proibido
    
    # 4. REGRA DE NEGÓCIO: Verifica se o pagador tem saldo suficiente.
    if pagador.saldo < valor_em_centavos:
        return jsonify({"erro": "Saldo insuficiente"}), 403
        
    # 5. REQUISITO: Consulta um serviço autorizado externo.
    
    if TEST_MODE_SKIP_AUTH:
        # Se o modo de teste é True, pulamos a checagem externa (para evitar o 503).
        print(f"DEBUG: Autorização Externa IGNORADA (TEST_MODE_SKIP_AUTH = {TEST_MODE_SKIP_AUTH})")
        time.sleep(0.5) # Pausa um pouco para simular a espera da rede.
    else:
        # Se o modo de teste for False, tentamos a chamada real ao Mocky.
        try:
            response = requests.get(URL_AUTORIZADOR) 
            autorizacao = response.json()
            
            print(f"DEBUG AUTORIZADOR: Status={response.status_code}, Mensagem={autorizacao.get('message')}")

            # Se o serviço retornar algo diferente de "Autorizado" ou status 200, nega.
            if response.status_code != 200 or autorizacao.get('message') != 'Autorizado':
                return jsonify({"erro": "Transferência não autorizada pelo serviço externo."}), 401
                
        except requests.exceptions.RequestException:
            # Se a conexão falhar totalmente, retorna erro 503.
            return jsonify({"erro": "Falha ao consultar serviço de autorização."}), 503
    
    # 6. TRANSAÇÃO CONSISTENTE: A lógica da transferência.
    pagador.saldo -= valor_em_centavos # Tira o valor do pagador.
    recebedor.saldo += valor_em_centavos # Adiciona o valor ao recebedor.

    db.session.commit() # Salva ambas as mudanças ao mesmo tempo (transação atômica).

    # 7. REQUISITO: Envia Notificações.
    notificar_usuario(pagador.email, f"Transferência de R$ {valor_em_reais:.2f} para {recebedor.nome} realizada.")
    notificar_usuario(recebedor.email, f"Você recebeu R$ {valor_em_reais:.2f} de {pagador.nome}.")

    # Retorna sucesso com os saldos atualizados.
    return jsonify({
        "mensagem": "Transferência realizada com sucesso!",
        "pagador": pagador.nome,
        "recebedor": recebedor.nome, 
        "valor": valor_em_reais,
        "saldo_pagador": converter_para_reais(pagador.saldo),
        "saldo_recebedor": converter_para_reais(recebedor.saldo)
    })

# --- ROTAS DE FRONTEND (Para Renderizar o HTML) ---
# Rotas para carregar arquivos HTML (assumindo que estão na pasta 'templates').

@app.route("/") # Define a rota principal (home).
def index():
    return render_template("index.html")
#  retorna e renderiza o arquivo index.html. Esta é a página inicial. 

@app.route("/cadastro") #Define a rota para a página de cadastro.
def cadastro():
    return render_template("cadastro.html")
# retorna o arquivo cadastro.html, que terá o formulário para cadastrar novos usuários.

@app.route("/lista") #Define a rota para a página de listagem de usuários.
def lista():
    return render_template("lista.html")
# retorna o arquivo lista.html, que fará uma chamada GET para a API e mostrar os usuários.

@app.route("/transferencia") #Define a rota para a página de transferência.
def transferencia():
    return render_template("transferencia.html")
# retorna o arquivo transferencia.html, que terá o formulário para fazer transferências entre usuários.

@app.route("/deposito") #Define a rota para a página de depósito.
def deposito():
    return render_template("deposito.html")
# retorna o arquivo deposito.html, que terá o formulário para fazer depósitos

# Este bloco só executa se o arquivo for rodado diretamente (e não importado).
if __name__ == "__main__":
    # Inicia o servidor web Flask no modo de debug (útil para desenvolvimento).
    app.run(debug=True)