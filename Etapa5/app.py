from abc import ABC, abstractmethod
from flask import Flask, redirect, render_template, request, url_for
from datetime import datetime
import json
import os

app = Flask(__name__)


class Cliente:

  def __init__(self, nome, cpf, salario, telefone):
    self.__nome = nome
    self.__cpf = cpf
    self.__salario = salario
    self.__telefone = telefone

  @property
  def nome(self):
    return self.__nome

  @property
  def cpf(self):
    return self.__cpf

  @property
  def salario(self):
    return self.__salario

  @property
  def telefone(self):
    return self.__telefone

class Transacao:

  def __init__(self, tipo, valor, data=None):
    self.__tipo = tipo
    self.__valor = float(valor)

    if data is None:
      self.__data = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    else:
      self.__data = data

  @property
  def tipo(self):
    return self.__tipo

  @property
  def valor(self):
    return self.__valor

  @property
  def data(self):
    return self.__data

  def __str__(self):
    return f"{self.__tipo}: R$ {self.__valor:.2f} - {self.__data}"

class Conta(ABC):

  def __init__(self, num_conta, cliente, saldo=0.0):
    self.__num_conta = num_conta
    self.__saldo = float(saldo)
    self.__cliente = cliente
    self.__transacoes = []

  @property
  def num_conta(self):
    return self.__num_conta

  @property
  def saldo(self):
    return self.__saldo

  @property
  def cliente(self):
    return self.__cliente

  @property
  def transacoes(self):
    return self.__transacoes

  def depositar(self, valor, tipo="Depósito"):
    if valor > 0:
      self.__saldo += valor
      self.transacoes.append(Transacao(tipo, valor))
      return True
    return False

  def sacar(self, valor, tipo="Saque"):
    if 0 < valor <= self.__saldo:
      self.__saldo -= valor
      self.transacoes.append(Transacao(tipo, valor))
      return True
    return False

  def transferir(self, valor, conta_desejada):
    if self == conta_desejada:
      return False

    if 0 < valor <= self.__saldo:
      self.__saldo -= valor
      conta_desejada.__saldo += valor

      self.transacoes.append(
          Transacao("Transferência enviada", valor)
      )

      conta_desejada.transacoes.append(
          Transacao("Transferência recebida", valor)
      )

      return True

    return False

  @abstractmethod
  def tipo_conta(self):
    pass


class ContaCorrente(Conta):

  def __init__(self, num_conta, cliente, saldo=0.0, taxa_manutencao=15.0):
    super().__init__(num_conta, cliente, saldo)
    self.__taxa_manutencao = float(taxa_manutencao)

  @property
  def taxa_manutencao(self):
    return self.__taxa_manutencao

  def tipo_conta(self):
    return "Corrente"

  def descontar_taxa(self):
    return super().sacar(
        self.__taxa_manutencao,
        "Taxa de manutenção"
    )


class ContaPoupanca(Conta):

  def __init__(self, num_conta, cliente, saldo=0.0, taxa_rendimento=0.01):
    super().__init__(num_conta, cliente, saldo)
    self.__taxa_rendimento = float(taxa_rendimento)

  @property
  def taxa_rendimento(self):
    return self.__taxa_rendimento

  def tipo_conta(self):
    return "Poupança"

  def aplicar_rendimento(self):
    rendimento = self.saldo * self.__taxa_rendimento

    if rendimento > 0:
      return self.depositar(rendimento, "Rendimento")

    return False


class Agencia:

  def __init__(self, nome, numero):
    self.__nome = nome
    self.__numero = numero
    self.__contas = []

  @property
  def nome(self):
    return self.__nome

  @property
  def numero(self):
    return self.__numero

  @property
  def contas(self):
    return self.__contas

  def adicionar_conta(self, conta):
    self.__contas.append(conta)

  def buscar_conta(self, numero):
    for conta in self.__contas:
      if conta.num_conta == numero:
        return conta
    return None

  def calcular_patrimonio_total(self):
    return sum(conta.saldo for conta in self.__contas)

def salvar_dados_bancarios():
  dados = {
    "nome": agencia_unica.nome,
    "numero": agencia_unica.numero,
    "contas": []
  }

  for conta in agencia_unica.contas:

    dados_conta = {
      "num_conta": conta.num_conta,
      "tipo": conta.tipo_conta(),
      "saldo": conta.saldo,

      "cliente": {
        "nome": conta.cliente.nome,
        "cpf": conta.cliente.cpf,
        "salario": conta.cliente.salario,
        "telefone": conta.cliente.telefone
      },

      "transacoes": []
    }

    if isinstance(conta, ContaCorrente):
      dados_conta["taxa_manutencao"] = conta.taxa_manutencao

    elif isinstance(conta, ContaPoupanca):
      dados_conta["taxa_rendimento"] = conta.taxa_rendimento

    for transacao in conta.transacoes:
      dados_conta["transacoes"].append({
        "tipo": transacao.tipo,
        "valor": transacao.valor,
        "data": transacao.data
      })

    dados["contas"].append(dados_conta)

  with open("dados_bancarios.json", "w", encoding="utf-8") as arquivo:
    json.dump(dados, arquivo, indent=4, ensure_ascii=False)

def carregar_dados_bancarios():

  if not os.path.exists("dados_bancarios.json"):
    return None

  with open("dados_bancarios.json", "r", encoding="utf-8") as arquivo:
    dados = json.load(arquivo)

  agencia = Agencia(dados["nome"], dados["numero"])

  for dados_conta in dados["contas"]:

    dados_cliente = dados_conta["cliente"]

    cliente = Cliente(
      dados_cliente["nome"],
      dados_cliente["cpf"],
      dados_cliente["salario"],
      dados_cliente["telefone"]
    )

    if dados_conta["tipo"] == "Corrente":

      conta = ContaCorrente(
        dados_conta["num_conta"],
        cliente,
        dados_conta["saldo"],
        dados_conta["taxa_manutencao"]
      )

    else:

      conta = ContaPoupanca(
        dados_conta["num_conta"],
        cliente,
        dados_conta["saldo"],
        dados_conta["taxa_rendimento"]
      )

    for dados_transacao in dados_conta["transacoes"]:

      transacao = Transacao(
        dados_transacao["tipo"],
        dados_transacao["valor"],
        dados_transacao["data"]
      )

      conta.transacoes.append(transacao)

    agencia.adicionar_conta(conta)

  return agencia

# Instâncias iniciais
agencia_unica = Agencia("Agência Central UFS", "001")
c1 = Cliente("Ana Beatriz", "123.456.789-00", 1600.0, "(79) 98888-1234")
c2 = Cliente("Pedro", "987.654.321-12", 2000.0, "(79) 96666-3333")
agencia_unica.adicionar_conta(
    ContaCorrente("1000-2", c1, saldo=500.0, taxa_manutencao=10.0)
)
agencia_unica.adicionar_conta(
    ContaPoupanca("2000-4", c2, saldo=1000.0, taxa_rendimento=0.005)
)

conta_teste = agencia_unica.buscar_conta("1000-2")
agencia_carregada = carregar_dados_bancarios()

if agencia_carregada:
  agencia_unica = agencia_carregada

conta_teste.depositar(200)
conta_teste.sacar(50)

print("Histórico de transações:")

for transacao in conta_teste.transacoes:
  print(transacao.tipo)
  print(transacao.valor)
  print(transacao.data)
  print("-------------------")

mensagem_feedback = ""


@app.route("/", methods=["GET", "POST"])
def index():
  global mensagem_feedback
  if request.method == "POST":
    acao = request.form.get("acao")
    if acao == "criar_conta":
      nome = request.form.get("nome")
      cpf = request.form.get("cpf")
      salario = float(request.form.get("salario", 0))
      telefone = request.form.get("telefone")
      num_conta = request.form.get("num_conta")
      tipo = request.form.get("tipo")
      saldo_inicial = float(request.form.get("saldo_inicial", 0))

      if agencia_unica.buscar_conta(num_conta):
        mensagem_feedback = f"Erro: Conta {num_conta} já existe."
      else:
        novo_cliente = Cliente(nome, cpf, salario, telefone)
        if tipo == "Corrente":
          nova_conta = ContaCorrente(num_conta, novo_cliente, saldo_inicial)
        else:
          nova_conta = ContaPoupanca(num_conta, novo_cliente, saldo_inicial)

        agencia_unica.adicionar_conta(nova_conta)
        mensagem_feedback = f"Conta {tipo} {num_conta} criada com sucesso!"

    elif acao == "operacao":
      num_origem = request.form.get("num_origem")
      tipo_op = request.form.get("tipo_op")
      valor = float(request.form.get("valor", 0))
      conta_origem = agencia_unica.buscar_conta(num_origem)

      if not conta_origem:
        mensagem_feedback = "Erro: Conta não encontrada."
      elif tipo_op == "depositar":
        conta_origem.depositar(valor)
        mensagem_feedback = f"Depósito de R$ {valor:.2f} realizado."
      elif tipo_op == "sacar":
        if not conta_origem.sacar(valor):
          mensagem_feedback = "Erro: Saldo insuficiente."
        else:
          mensagem_feedback = f"Saque de R$ {valor:.2f} realizado."
      elif tipo_op == "transferir":
        num_destino = request.form.get("num_destino")
        conta_destino = agencia_unica.buscar_conta(num_destino)
        if not conta_destino:
          mensagem_feedback = "Erro: Destino não encontrado."
        elif conta_origem.transferir(valor, conta_destino):
          mensagem_feedback = "Transferência realizada!"
        else:
          mensagem_feedback = "Erro na transferência."
      elif tipo_op == "taxa_manutencao":
        if isinstance(conta_origem, ContaCorrente):
          if conta_origem.descontar_taxa():
            mensagem_feedback = "Taxa de manutenção descontada com sucesso!"
          else:
            mensagem_feedback = "Erro: Saldo insuficiente para descontar taxa."
        else:
          mensagem_feedback = (
              "Erro: Esta operação é apenas para Conta Corrente."
          )
      elif tipo_op == "rendimento":
        if isinstance(conta_origem, ContaPoupanca):
          conta_origem.aplicar_rendimento()
          mensagem_feedback = "Rendimento aplicado com sucesso!"
        else:
          mensagem_feedback = "Erro: Esta operação é apenas para Conta Poupança."
    salvar_dados_bancarios()
    return redirect(url_for("index"))

  msg_atual = mensagem_feedback
  mensagem_feedback = ""
  return render_template(
      "index.html",
      agencia=agencia_unica,
      patrimonio=agencia_unica.calcular_patrimonio_total(),
      mensagem=msg_atual,
  )


if __name__ == "__main__":
  app.run(debug=True)
