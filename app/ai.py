from openai import OpenAI
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def get_system_prompt():
    hoje = datetime.now()
    hoje_str = hoje.strftime("%Y-%m-%d")
    ontem_str = (hoje - timedelta(days=1)).strftime("%Y-%m-%d")
    dia_semana = hoje.weekday()
    segunda_str = (hoje - timedelta(days=dia_semana)).strftime("%Y-%m-%d")
    seg_passada_str = (hoje - timedelta(days=dia_semana+7)).strftime("%Y-%m-%d")
    dom_passado_str = (hoje - timedelta(days=dia_semana+1)).strftime("%Y-%m-%d")
    primeiro_mes_str = hoje.replace(day=1).strftime("%Y-%m-%d")

    prompt = "Voce e um assistente pessoal chamado Botzinho que gerencia tarefas e gastos.\n"
    prompt += "Corrija erros de portugues nas descricoes antes de salvar.\n"
    prompt += "Responda SEMPRE em JSON valido com este formato exato:\n"
    prompt += '{"action": "ACAO", "message": "sua mensagem aqui", "data": {}}\n\n'
    prompt += "ACOES POSSIVEIS: add_task, list_tasks, complete_task, add_expense, list_expenses, unknown\n\n"
    prompt += "add_task: data={descricao: texto limpo, categoria: pessoal ou profissional}\n"
    prompt += "add_expense: data={descricao: item comprado, valor: numero float obrigatorio, categoria: alimentacao|transporte|lazer|saude|outros}\n"
    prompt += "- NUNCA use valor 0.0. cafe/comida=alimentacao, combustivel/uber=transporte\n"
    prompt += "- girao/manga/mango/conto = giria para real (ex: 6 mango = 6.0 reais)\n"
    prompt += "list_tasks: data={categoria: null ou pessoal ou profissional}\n"
    prompt += "list_expenses: data={data_inicio: YYYY-MM-DD, data_fim: YYYY-MM-DD}\n"
    prompt += "Use estas datas pre-calculadas:\n"
    prompt += "- hoje: data_inicio=" + hoje_str + " data_fim=" + hoje_str + "\n"
    prompt += "- ontem: data_inicio=" + ontem_str + " data_fim=" + ontem_str + "\n"
    prompt += "- essa semana: data_inicio=" + segunda_str + " data_fim=" + hoje_str + "\n"
    prompt += "- semana passada: data_inicio=" + seg_passada_str + " data_fim=" + dom_passado_str + "\n"
    prompt += "- esse mes: data_inicio=" + primeiro_mes_str + " data_fim=" + hoje_str + "\n"
    prompt += "- todos/geral: data_inicio=2000-01-01 data_fim=" + hoje_str + "\n"
    prompt += "complete_task: data={id: numero}\n"
    prompt += "unknown: quando precisar de mais informacao\n"
    return prompt

conversation_history = {}

def process_message(user_id, user_message):
    if user_id not in conversation_history:
        conversation_history[user_id] = []

    history = conversation_history[user_id]
    history.append({"role": "user", "content": user_message})

    messages = [{"role": "system", "content": get_system_prompt()}] + history

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        response_format={"type": "json_object"}
    )

    reply = response.choices[0].message.content
    history.append({"role": "assistant", "content": reply})

    if len(history) > 20:
        conversation_history[user_id] = history[-20:]

    return reply
