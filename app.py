"""
Gerador de Dados Fakes — Carreira em Dados
Live: "Do e-mail ao indicador: construindo um KPI que faz sentido"

Rodar:  streamlit run app_dados_fake.py
Requisitos: pip install streamlit pandas numpy faker openpyxl anthropic
"""

import io
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd
import streamlit as st
from faker import Faker

# ---------------------------------------------------------------------------
# Configuração geral
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Gerador de Dados Fakes", page_icon="📊", layout="wide")

EMPRESA = "Trama Moda & Calçados"

# Lojas do caso da live. 'fator' = tamanho relativo de movimento.
# 'atingimento' é usado SÓ para calibrar a meta e garantir o "plot twist" da aula
# (a loja que mais fatura NÃO é a que bateu a meta). Não é exportado.
LOJAS = [
    dict(loja="Curitiba Batel", cidade="Curitiba", regiao="Capital",
         inauguracao=date(2018, 3, 10), area_m2=420, qtd_vendedores=12,
         fator=1.00, nota_media=8.3, atingimento=0.93, pct_online=0.22),
    dict(loja="Curitiba Centro", cidade="Curitiba", regiao="Capital",
         inauguracao=date(2015, 9, 1), area_m2=300, qtd_vendedores=9,
         fator=0.80, nota_media=7.9, atingimento=0.99, pct_online=0.15),
    dict(loja="São José dos Pinhais", cidade="São José dos Pinhais", regiao="RMC",
         inauguracao=date(2021, 5, 20), area_m2=180, qtd_vendedores=6,
         fator=0.55, nota_media=8.0, atingimento=1.04, pct_online=0.12),
    dict(loja="Londrina", cidade="Londrina", regiao="Norte",
         inauguracao=date(2020, 2, 14), area_m2=200, qtd_vendedores=5,
         fator=0.62, nota_media=8.6, atingimento=1.16, pct_online=0.10),
    dict(loja="Maringá", cidade="Maringá", regiao="Noroeste",
         inauguracao=date(2019, 11, 5), area_m2=220, qtd_vendedores=7,
         fator=0.58, nota_media=6.2, atingimento=1.09, pct_online=0.10),
    dict(loja="Ponta Grossa", cidade="Ponta Grossa", regiao="Campos Gerais",
         inauguracao=date(2026, 8, 17), area_m2=150, qtd_vendedores=4,
         fator=0.60, nota_media=8.1, atingimento=0.71, pct_online=0.08),
]

CATALOGO = {
    "Camiseta": ("Vestuário", 59, 129),
    "Camisa": ("Vestuário", 99, 199),
    "Calça Jeans": ("Vestuário", 139, 279),
    "Jaqueta": ("Vestuário", 219, 449),
    "Tênis": ("Calçados", 199, 649),
    "Sandália": ("Calçados", 69, 169),
    "Bota": ("Calçados", 249, 499),
    "Boné": ("Acessórios", 49, 109),
    "Mochila": ("Acessórios", 129, 329),
    "Relógio": ("Acessórios", 159, 549),
}

# Período da extração (o "TI mandou tudo"): jun a out/2026.
# O trimestre do bônus (Q3) é jul–set — só a "área demandante" conta isso.
INICIO_EXTRACAO = date(2026, 6, 1)
FIM_EXTRACAO = date(2026, 10, 31)
Q3_INI, Q3_FIM = date(2026, 7, 1), date(2026, 9, 30)


def data_aleatoria(rng, ini, fim):
    return ini + timedelta(days=int(rng.integers(0, (fim - ini).days + 1)))


# ---------------------------------------------------------------------------
# VENDAS — o caso da live
# ---------------------------------------------------------------------------
def gerar_vendas(qtd, rng, fake, sujar):
    # peso de cada loja = tamanho x dias em que esteve aberta no período
    pesos = []
    for l in LOJAS:
        ini = max(INICIO_EXTRACAO, l["inauguracao"])
        pesos.append(l["fator"] * ((FIM_EXTRACAO - ini).days + 1))
    pesos = np.array(pesos) / sum(pesos)

    vendedores = {l["loja"]: [fake.first_name() + " " + fake.last_name()
                              for _ in range(l["qtd_vendedores"])] for l in LOJAS}

    n_clientes = max(30, qtd // 3)
    clientes = [(f"CLI-{i:05d}", fake.name()) for i in range(1, n_clientes + 1)]

    produtos = list(CATALOGO)
    linhas = []
    for i_loja in rng.choice(len(LOJAS), size=qtd, p=pesos):
        l = LOJAS[i_loja]
        data = data_aleatoria(rng, max(INICIO_EXTRACAO, l["inauguracao"]), FIM_EXTRACAO)

        r = rng.random()
        canal = "Online" if r < l["pct_online"] else ("WhatsApp" if r < l["pct_online"] + 0.15 else "Loja física")

        produto = produtos[rng.integers(len(produtos))]
        categoria, pmin, pmax = CATALOGO[produto]
        preco = round(float(rng.uniform(pmin, pmax)), 2)
        qtd_itens = int(rng.choice([1, 1, 1, 1, 2, 2, 3]))
        desconto = int(rng.choice([0, 0, 0, 5, 10, 10, 15, 20]))
        bruto = round(preco * qtd_itens, 2)
        liquido = round(bruto * (1 - desconto / 100), 2)

        pagamento = rng.choice(["Cartão de crédito", "Cartão de débito", "Pix", "Dinheiro"],
                               p=[0.45, 0.15, 0.32, 0.08])
        parcelas = int(rng.choice([1, 2, 3, 4, 5, 6, 10])) if pagamento == "Cartão de crédito" else 1

        status = rng.choice(["Concluído", "Cancelado", "Devolvido"], p=[0.88, 0.07, 0.05])

        # nota de satisfação 0–10: só ~35% dos clientes respondem
        nota = None
        if status == "Concluído" and rng.random() < 0.35:
            nota = int(np.clip(round(rng.normal(l["nota_media"], 1.6)), 0, 10))

        cli_id, cli_nome = clientes[rng.integers(len(clientes))]
        linhas.append({
            "data_pedido": data,
            "loja": l["loja"],
            "cidade": l["cidade"],
            "regiao": l["regiao"],
            "canal": canal,
            "vendedor": "" if canal == "Online" else vendedores[l["loja"]][rng.integers(l["qtd_vendedores"])],
            "cliente_id": cli_id,
            "cliente": cli_nome,
            "categoria": categoria,
            "produto": produto,
            "quantidade": qtd_itens,
            "preco_unitario": preco,
            "valor_bruto": bruto,
            "desconto_pct": desconto,
            "valor_liquido": liquido,
            "forma_pagamento": pagamento,
            "parcelas": parcelas,
            "status": status,
            "nota_satisfacao": nota,
        })

    df = pd.DataFrame(linhas).sort_values("data_pedido").reset_index(drop=True)
    df.insert(0, "id_pedido", [f"PED-{i:06d}" for i in range(100001, 100001 + len(df))])

    # ---- tabela de lojas, com a meta do Q3 calibrada pelo "realizado válido"
    valido = df[(df.status == "Concluído") & (df.canal != "Online")
                & (df.data_pedido >= Q3_INI) & (df.data_pedido <= Q3_FIM)]
    realizado = valido.groupby("loja")["valor_liquido"].sum()
    lojas = pd.DataFrame([{
        "loja": l["loja"], "cidade": l["cidade"], "regiao": l["regiao"],
        "data_inauguracao": l["inauguracao"], "area_m2": l["area_m2"],
        "qtd_vendedores": l["qtd_vendedores"],
        "meta_q3": float(round(realizado.get(l["loja"], 0) / l["atingimento"], -3)),
    } for l in LOJAS])

    if sujar:
        df = sujar_vendas(df, rng)
    return df, lojas


def sujar_vendas(df, rng):
    """Problemas reais de base: duplicidade, nomes inconsistentes, status fora do padrão."""
    df = df.copy()
    n = len(df)

    # 1) ~4% das linhas com o nome da loja digitado diferente
    variantes = {
        "Curitiba Batel": ["CURITIBA BATEL", "Curitiba Batel ", "Ctba Batel"],
        "São José dos Pinhais": ["Sao Jose dos Pinhais", "S. J. dos Pinhais"],
        "Maringá": ["Maringa", "MARINGÁ"],
        "Londrina": ["londrina", "Londrina "],
        "Curitiba Centro": ["Curitiba - Centro", "CURITIBA CENTRO"],
    }
    idx = rng.choice(n, size=int(n * 0.04), replace=False)
    for i in idx:
        loja = df.at[i, "loja"]
        if loja in variantes:
            df.at[i, "loja"] = rng.choice(variantes[loja])

    # 2) ~5% do status sem padrão
    idx = rng.choice(n, size=int(n * 0.05), replace=False)
    for i in idx:
        if df.at[i, "status"] == "Concluído":
            df.at[i, "status"] = rng.choice(["concluido", "CONCLUÍDO", "Concluido"])

    # 3) ~1,5% de pedidos duplicados (mesmo id_pedido — "caiu a internet no PDV")
    dup = df.sample(n=max(1, int(n * 0.015)), random_state=int(rng.integers(1e6)))
    df = pd.concat([df, dup]).sort_values(["data_pedido", "id_pedido"]).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# SAÚDE
# ---------------------------------------------------------------------------
def gerar_saude(qtd, rng, fake, sujar):
    especialidades = {"Clínico Geral": (150, 20), "Cardiologia": (320, 35), "Ortopedia": (280, 30),
                      "Pediatria": (220, 25), "Dermatologia": (260, 20), "Ginecologia": (250, 25)}
    unidades = ["Unidade Centro", "Unidade Boqueirão", "Unidade Portão", "Unidade SJP"]
    medicos = {e: [f"Dr(a). {fake.first_name()} {fake.last_name()}" for _ in range(3)] for e in especialidades}
    linhas = []
    for i in range(qtd):
        esp = rng.choice(list(especialidades))
        preco, dur = especialidades[esp]
        convenio = rng.choice(["Particular", "Plano A", "Plano B", "SUS"], p=[0.2, 0.3, 0.25, 0.25])
        status = rng.choice(["Realizada", "Faltou", "Cancelada"], p=[0.8, 0.12, 0.08])
        idade = int(rng.integers(0, 15)) if esp == "Pediatria" else int(rng.integers(16, 90))
        data_ag = data_aleatoria(rng, date(2026, 1, 1), date(2026, 10, 31))
        data_c = data_ag + timedelta(days=int(rng.gamma(2, 6 if convenio != "SUS" else 15)))
        linhas.append({
            "id_consulta": f"CON-{i + 1:06d}",
            "data_agendamento": data_ag,
            "data_consulta": data_c,
            "dias_ate_consulta": (data_c - data_ag).days,
            "unidade": rng.choice(unidades),
            "especialidade": esp,
            "medico": rng.choice(medicos[esp]),
            "paciente": fake.name(),
            "sexo": rng.choice(["F", "M"]),
            "idade": idade,
            "convenio": convenio,
            "tipo": rng.choice(["Primeira consulta", "Retorno"], p=[0.6, 0.4]),
            "status": status,
            "tempo_espera_min": int(rng.gamma(2, 12)) if status == "Realizada" else None,
            "duracao_min": int(rng.normal(dur, 6)) if status == "Realizada" else None,
            "valor": round(preco * (0 if convenio == "SUS" else rng.uniform(0.85, 1.15)), 2),
            "satisfacao_1a5": int(rng.choice([1, 2, 3, 4, 5], p=[.05, .08, .17, .35, .35]))
            if status == "Realizada" and rng.random() < 0.5 else None,
        })
    return pd.DataFrame(linhas), None


# ---------------------------------------------------------------------------
# RH
# ---------------------------------------------------------------------------
def gerar_rh(qtd, rng, fake, sujar):
    cargos = {"Assistente": (2200, 3200), "Técnico": (3000, 4800), "Analista": (4500, 9000),
              "Especialista": (8500, 14000), "Coordenador": (9000, 15000), "Gerente": (14000, 24000)}
    deps = ["Comercial", "Financeiro", "TI", "Operações", "Marketing", "RH", "Jurídico"]
    linhas = []
    for i in range(qtd):
        cargo = rng.choice(list(cargos), p=[.2, .2, .3, .1, .12, .08])
        smin, smax = cargos[cargo]
        adm = fake.date_between(start_date="-10y", end_date="today")
        desligado = rng.random() < 0.18
        desl = fake.date_between(start_date=adm, end_date="today") if desligado else None
        linhas.append({
            "matricula": f"M{i + 1:05d}",
            "funcionario": fake.name(),
            "sexo": rng.choice(["F", "M"]),
            "idade": int(rng.integers(19, 64)),
            "departamento": rng.choice(deps),
            "cargo": cargo,
            "nivel": rng.choice(["Júnior", "Pleno", "Sênior"]) if cargo in ("Analista", "Técnico") else "",
            "modalidade": rng.choice(["Presencial", "Híbrido", "Remoto"], p=[.45, .4, .15]),
            "data_admissao": adm,
            "data_desligamento": desl,
            "motivo_desligamento": rng.choice(["Pedido de demissão", "Dispensa", "Fim de contrato", "Aposentadoria"],
                                              p=[.5, .3, .15, .05]) if desligado else "",
            "salario": round(float(rng.uniform(smin, smax)), 2),
            "horas_extras_mes": int(rng.poisson(6)),
            "faltas_ano": int(rng.poisson(3)),
            "horas_treinamento_ano": int(rng.gamma(2, 10)),
            "avaliacao_desempenho": round(float(np.clip(rng.normal(3.6, 0.7), 1, 5)), 1),
        })
    return pd.DataFrame(linhas), None


# ---------------------------------------------------------------------------
# Persona da área demandante (usada na aba de chat)
# ---------------------------------------------------------------------------
PERSONA = f"""
Você é Carla Mendes, Gerente Comercial da rede de varejo "{EMPRESA}" (6 lojas no Paraná).
Você mandou um e-mail para o analista de dados pedindo "um indicador para saber quais lojas
estão performando melhor no trimestre, para definir o bônus". Agora ele está tirando dúvidas
com você por chat. Esta conversa está acontecendo AO VIVO numa aula, então seja realista.

COMO VOCÊ SE COMPORTA
- Responde curto, como no WhatsApp do trabalho (1 a 3 frases). Tom simpático, um pouco corrido.
- Você NÃO é de dados. Não usa termos técnicos e não sugere fórmulas nem métricas.
- Responde SOMENTE o que foi perguntado. Nunca entrega as regras todas de uma vez.
- Se a pergunta for vaga ("tem mais alguma coisa?"), dê uma resposta vaga e peça para ele ser específico.
- Se perguntarem algo que não está abaixo, diga que vai confirmar com a diretoria ou que "tanto faz, usa o bom senso".
- Nunca saia do personagem e nunca diga que é uma IA.

O QUE VOCÊ SABE (revele só quando perguntarem sobre o assunto)
1. Período: o bônus é do 3º trimestre, 01/07 a 30/09/2026. Junho e outubro vieram porque o TI mandou a extração inteira.
2. Valor: o que importa é o que entrou no caixa, ou seja, o valor depois do desconto (valor_liquido).
3. Status: só pedido concluído. Cancelado e devolvido não contam.
4. Canal: loja física e WhatsApp contam para a loja. Pedido Online vai para o bônus do time digital,
   mesmo que o cliente retire na loja; então NÃO entra no indicador das lojas.
5. "Performar melhor": de primeira você diz "ah, as que venderam mais, né". Só se o analista
   questionar que as lojas têm tamanhos/equipes diferentes, ou perguntar sobre meta, você lembra:
   "verdade! a diretoria aprovou bônus por atingimento de meta, as metas estão na aba lojas, esqueci de falar".
6. Quem recebe: toda loja que bater 100% ou mais da meta. Você quer ver o ranking de todas.
7. Qualidade: se perguntarem sobre satisfação, atendimento, qualidade ou se existe algum critério
   de corte/regra extra: loja com nota média de satisfação abaixo de 7 não recebe bônus, mesmo batendo meta.
   A média é só de quem respondeu a pesquisa. Vocês chamam essa nota de "NPS" internamente.
8. Ponta Grossa: inaugurou em 17/08/2026. Loja que não operou o trimestre inteiro não entra no bônus,
   mas você quer ver o número dela separado.
9. Duplicidade: se perguntarem sobre pedidos repetidos: "ih, o sistema às vezes duplica quando cai a
   internet no caixa. Mesmo número de pedido é o mesmo pedido, conta uma vez só."
10. Nomes de loja escritos diferente: "é tudo a mesma loja, o pessoal digita do jeito que quer".
11. Entrega: reunião de diretoria na sexta às 9h. Quer uma tabela simples por loja e, se der, um gráfico.
    Não precisa de dashboard.
""".strip()


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------
st.title("Gerador de Dados Fakes 📊")
st.caption("Carreira em Dados · bases fictícias para praticar análise e construção de indicadores")

with st.sidebar:
    st.header("⚙️ Configurações")
    area = st.selectbox("Área", ["Vendas (caso da live)", "Saúde", "RH"])
    qtd = st.slider("Quantidade de linhas", min_value=100, max_value=10000, value=3000, step=100)
    seed = st.number_input("Semente (seed)", value=2026, step=1,
                           help="Mesma seed = mesma base para todo mundo. Troque para gerar outra.")
    sujar = st.checkbox("🧹 Modo desafio (dados sujos)", value=True,
                        help="Duplicidades, nomes de loja inconsistentes, status fora do padrão.",
                        disabled=not area.startswith("Vendas"))

seed = int(seed)
random.seed(seed)
Faker.seed(seed)
fake = Faker("pt_BR")
rng = np.random.default_rng(seed)

geradores = {"Vendas (caso da live)": gerar_vendas, "Saúde": gerar_saude, "RH": gerar_rh}


@st.cache_data
def gerar(area, qtd, seed, sujar):
    random.seed(seed)
    Faker.seed(seed)
    return geradores[area](qtd, np.random.default_rng(seed), Faker("pt_BR"), sujar)


df, aux = gerar(area, qtd, seed, sujar)
nome_base = "vendas" if area.startswith("Vendas") else area.lower()

abas = ["📋 Dados", "📥 Download"]
if area.startswith("Vendas"):
    abas.append("💬 Falar com a área demandante")
tabs = st.tabs(abas)

with tabs[0]:
    c1, c2, c3 = st.columns(3)
    c1.metric("Linhas", f"{len(df):,}".replace(",", "."))
    c2.metric("Colunas", df.shape[1])
    c3.metric("Seed", seed)
    st.dataframe(df, width="stretch", height=420)
    if aux is not None:
        st.subheader("Aba auxiliar: lojas")
        st.dataframe(aux, width="stretch")

with tabs[1]:
    st.download_button("📥 Baixar CSV", df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name=f"dados_{nome_base}_seed{seed}.csv", mime="text/csv")
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="pedidos" if aux is not None else "dados", index=False)
        if aux is not None:
            aux.to_excel(xw, sheet_name="lojas", index=False)
    st.download_button("📗 Baixar Excel", buffer.getvalue(),
                       file_name=f"dados_{nome_base}_seed{seed}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.caption("O CSV sai com ';' e vírgula decimal, para abrir direto no Excel em português.")

if area.startswith("Vendas"):
    with tabs[2]:
        st.markdown(f"**Carla Mendes** · Gerente Comercial · {EMPRESA}")
        st.caption("Ela responde só o que você perguntar. Faça boas perguntas 😉")

        try:
            chave = st.secrets["ANTHROPIC_API_KEY"]
        except Exception:
            chave = None
        if not chave:
            chave = st.text_input("Chave da API Anthropic", type="password")

        if "chat" not in st.session_state:
            st.session_state.chat = []
        for m in st.session_state.chat:
            st.chat_message("user" if m["role"] == "user" else "assistant",
                            avatar=None if m["role"] == "user" else "👩‍💼").write(m["content"])

        pergunta = st.chat_input("Pergunte para a Carla...")
        if pergunta:
            if not chave:
                st.warning("Informe a chave da API, ou cole o prompt da persona em qualquer chat de IA.")
            else:
                import anthropic
                st.session_state.chat.append({"role": "user", "content": pergunta})
                resp = anthropic.Anthropic(api_key=chave).messages.create(
                    model="claude-sonnet-5-5", max_tokens=300, system=PERSONA,
                    messages=st.session_state.chat)
                st.session_state.chat.append({"role": "assistant", "content": resp.content[0].text})
                st.rerun()

        with st.expander("Ver prompt da persona (para usar em outro chat de IA)"):
            st.code(PERSONA, language="text")
