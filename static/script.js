// static/script.js

// Minha função auxiliar para garantir que o valor fique no formato de dinheiro (R$).
function formatarMoeda(valor) {
    // Pego o valor, garanto que tenha 2 casas decimais e troco o ponto (que é o padrão do JavaScript) pela vírgula (que usamos no Brasil).
    return parseFloat(valor).toFixed(2).replace('.', ',');
}

// ------------------------------------------
// 1. Lógica de Cadastro (POST /usuarios)
// ------------------------------------------

// Pego o formulário e o lugar onde vou mostrar se deu certo ou errado.
const formCadastro = document.getElementById('form-cadastro'); 
const feedbackCadastro = document.getElementById('feedback-cadastro');

// Só executo essa parte se eu estiver na página de cadastro (se o formulário existir).
if (formCadastro) {
    // Adiciono um "ouvinte" para quando o botão de enviar for clicado.
    formCadastro.addEventListener('submit', async (event) => {
        event.preventDefault(); // SUPER IMPORTANTE: Cancela o envio padrão do formulário para que a página não recarregue.

        // Pego os dados que o usuário digitou/selecionou nos campos.
        const nome = document.getElementById('nome').value;
        const email = document.getElementById('email').value;
        const tipo = document.getElementById('tipo').value; // Vai ser 'comum' ou 'lojista'.

        feedbackCadastro.innerHTML = ''; // Limpo a mensagem anterior antes de tentar de novo.

        try {
            // Faço a chamada para a API Flask usando o 'fetch'. O 'await' espera a resposta.
            const response = await fetch('/usuarios', {
                method: 'POST', // É POST porque estou CRIANDO um novo recurso (usuário).
                headers: { 'Content-Type': 'application/json' }, // Digo que estou enviando dados em formato JSON.
                body: JSON.stringify({ nome, email, tipo }) // Converto os dados para JSON para enviar.
            });

            // Pego a resposta que veio da API (o JSON) e converto para um objeto que o JavaScript entende.
            const data = await response.json();

            // Checo se a requisição deu certo (status HTTP 2xx).
            if (response.ok) {
                // Se deu certo, mostro sucesso e limpo o formulário.
                feedbackCadastro.innerHTML = `<div class="alert alert-success">✅ Cadastro feito com sucesso! ID do usuário: ${data.id}</div>`;
                formCadastro.reset();
            } else {
                // Se deu erro (ex: e-mail duplicado, campo vazio), pego a mensagem de erro que a API me mandou.
                feedbackCadastro.innerHTML = `<div class="alert alert-danger">❌ Erro no cadastro: ${data.erro || data.mensagem}</div>`;
            }

        } catch (error) {
            // Capturo qualquer erro de conexão (se a API estiver desligada, por exemplo).
            feedbackCadastro.innerHTML = `<div class="alert alert-danger">❌ Erro de conexão com o servidor.</div>`;
            console.error('Erro ao cadastrar:', error);
        }
    });
}


// ------------------------------------------
// 2. Lógica de Listagem de Usuários (GET /usuarios)
// ------------------------------------------

// Pego a tabela HTML onde os usuários vão aparecer.
const tabelaUsuarios = document.getElementById('tabela-usuarios-body'); 
// Pego o lugar para mostrar a mensagem de 'carregando'.
const loadingMessage = document.getElementById('loading-message');

// Só executo essa parte se eu estiver na página de listagem.
if (tabelaUsuarios) {
    
    // Função para ir na API e buscar todos os usuários.
    async function listarUsuarios() {
        loadingMessage.innerHTML = 'Carregando usuários...'; // Aviso o usuário que estou trabalhando.
        tabelaUsuarios.innerHTML = ''; // Limpo a tabela antes de buscar novos dados.

        try {
            // Faço a chamada GET para a API /usuarios.
            const response = await fetch('/usuarios');
            const data = await response.json(); // Converto a resposta para JSON.

            if (response.ok) {
                loadingMessage.innerHTML = ''; // Se deu certo, tiro a mensagem de carregando.
                
                // Verifico se veio a lista e se tem gente cadastrada.
                if (data.usuarios && data.usuarios.length > 0) {
                    // Passo por cada usuário da lista.
                    data.usuarios.forEach(usuario => {
                        const saldoFormatado = formatarMoeda(usuario.saldo); // Formato o saldo para R$ 0,00.
                        
                        // Crio uma nova linha na tabela.
                        const row = tabelaUsuarios.insertRow();
                        // Preencho a linha com os dados do usuário.
                        row.innerHTML = `
                            <td>${usuario.id}</td>
                            <td>${usuario.nome}</td>
                            <td>${usuario.email}</td>
                            <td>${usuario.tipo}</td>
                            <td>R$ ${saldoFormatado}</td> 
                        `;
                    });
                } else {
                    // Se a lista veio vazia.
                    loadingMessage.innerHTML = '<div class="alert alert-info">Nenhum usuário cadastrado.</div>';
                }
            } else {
                // Se o servidor retornou um erro ao tentar listar.
                loadingMessage.innerHTML = `<div class="alert alert-danger">❌ Erro ao listar: ${data.erro || 'Erro desconhecido'}</div>`;
            }

        } catch (error) {
            // Erro de rede.
            loadingMessage.innerHTML = '<div class="alert alert-danger">❌ Falha de conexão ao buscar dados.</div>';
            console.error('Erro ao listar usuários:', error);
        }
    }
    // Chamo a função 'listarUsuarios' para que ela comece a rodar assim que a página carregar.
    document.addEventListener('DOMContentLoaded', listarUsuarios);
}


// ------------------------------------------
// 3. Lógica de Depósito (POST /depositar)
// ------------------------------------------

const formDeposito = document.getElementById('form-deposito');
const feedbackDeposito = document.getElementById('feedback-deposito');

// Só executo se eu estiver na página de depósito.
if (formDeposito) {
    formDeposito.addEventListener('submit', async (event) => {
        event.preventDefault();

        // Pego o ID de quem vai depositar e o valor.
        const id_usuario = document.getElementById('id_usuario_deposito').value;
        const valor = parseFloat(document.getElementById('valor_deposito').value); // Transformo o texto do campo em um número.

        feedbackDeposito.innerHTML = '';

        try {
            // Chamo a rota /depositar da API (POST).
            const response = await fetch('/depositar', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    // Envio o ID como número inteiro (parseInt) e o valor como número.
                    id_usuario: parseInt(id_usuario),
                    valor: valor 
                })
            });

            const data = await response.json();

            if (response.ok) {
                // Se deu sucesso, formato os valores para mostrar na mensagem de confirmação.
                const novo_saldo_formatado = formatarMoeda(data.novo_saldo);
                const valor_formatado = formatarMoeda(valor);

                const msg = `✅ Depósito de R$ ${valor_formatado} realizado! Novo saldo: R$ ${novo_saldo_formatado}`;
                feedbackDeposito.innerHTML = `<div class="alert alert-success">${msg}</div>`;
                formDeposito.reset();
            } else {
                // Se o servidor disse que deu erro (ex: usuário não existe).
                feedbackDeposito.innerHTML = `<div class="alert alert-danger">❌ Erro: ${data.erro || data.mensagem}</div>`;
            }

        } catch (error) {
            // Erro de conexão ou se o valor digitado não for um número válido.
            feedbackDeposito.innerHTML = `<div class="alert alert-danger">❌ Erro de conexão ou valor inválido.</div>`;
            console.error('Erro ao depositar:', error);
        }
    });
}


// ------------------------------------------
// 4. Lógica de Transferência (POST /transacoes)
// ------------------------------------------

const formTransferencia = document.getElementById('form-transferencia');
const feedbackTransferencia = document.getElementById('feedback-transferencia');

// Só executo se eu estiver na página de transferência.
if (formTransferencia) {
    formTransferencia.addEventListener('submit', async (event) => {
        event.preventDefault();

        // Pego o pagador, o recebedor e o valor.
        const id_pagador = document.getElementById('id_pagador').value;
        const id_recebedor = document.getElementById('id_recebedor').value;
        const valor = parseFloat(document.getElementById('valor').value); 

        feedbackTransferencia.innerHTML = '';

        try {
            // Chamo a rota /transacoes da API (POST).
            const response = await fetch('/transacoes', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    // Converto os IDs para número inteiro para garantir que a API receba certo.
                    id_pagador: parseInt(id_pagador),
                    id_recebedor: parseInt(id_recebedor),
                    valor: valor
                })
            });

            const data = await response.json();

            if (response.ok) {
                // Se a transação deu certo:
                const valor_formatado = formatarMoeda(valor);
                
                // Pego os saldos atualizados que o servidor me mandou e formato.
                const saldo_pagador_formatado = formatarMoeda(data.saldo_pagador);
                const saldo_recebedor_formatado = formatarMoeda(data.saldo_recebedor);

                // Monto uma mensagem bem detalhada mostrando tudo o que aconteceu.
                let msg = `✅ ${data.mensagem} | Valor: R$ ${valor_formatado}<br>`;
                msg += `Saldo de ${data.pagador}: R$ ${saldo_pagador_formatado}<br>`;
                msg += `Saldo de ${data.recebedor}: R$ ${saldo_recebedor_formatado}`;
                
                feedbackTransferencia.innerHTML = `<div class="alert alert-success">${msg}</div>`;
                formTransferencia.reset();
            } else {
                // Se falhou (saldo insuficiente, lojista tentando pagar, não autorizado):
                feedbackTransferencia.innerHTML = `<div class="alert alert-danger">❌ Falha na Transação: ${data.erro || data.mensagem}</div>`;
            }

        } catch (error) {
            // Erro de conexão.
            feedbackTransferencia.innerHTML = `<div class="alert alert-danger">❌ Erro de conexão com o servidor.</div>`;
            console.error('Erro ao transferir:', error);
        }
    });
}