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
    agora_str = hoje.strftime("%Y-%m-%d %H:%M")

    prompt = "Voce e um assistente pessoal chamado Botzinho que gerencia tarefas, gastos e lembretes.\n"
    prompt += "Corrija erros de portugues nas descricoes antes de salvar.\n"
    prompt += "Responda SEMPRE em JSON valido com este formato:\n"
    prompt += '{"action": "ACAO", "message": "sua mensagem", "data": {}}\n\n'
    prompt += "ACOES: add_task, list_tasks, complete_task, add_expense, list_expenses, add_reminder, list_reminders, unknown\n\n"

    prompt += "=== add_task ===\n"
    prompt += 'data: {"descricao": "texto limpo", "categoria": "pessoal ou profissional"}\n'
    prompt += "- trabalho/empresa/cliente/reuniao/projeto = profissional\n\n"

    prompt += "=== add_expense ===\n"
    prompt += 'data: {"descricao": "item", "valor": float, "categoria": "alimentacao|transporte|lazer|saude|outros", "data_gasto": "YYYY-MM-DD"}\n'
    prompt += "- NUNCA use valor 0.0\n"
    prompt += "- alimentacao: cafe, comida, mercado, restaurante, queijo, pao, fruta, pipoca\n"
    prompt += "- transporte: uber, taxi, combustivel, gasolina, onibus\n"
    prompt += "- data_gasto: se nao informado use " + hoje_str + "\n\n"

    prompt += "=== add_reminder ===\n"
    prompt += 'data: {"descricao": "o que lembrar", "data_hora": "YYYY-MM-DD HH:MM", "recorrente": false, "frequencia": null}\n'
    prompt += "- data_hora: extraia da mensagem. Agora e " + agora_str + "\n"
    prompt += "- 'amanha as 10h' = " + (hoje + timedelta(days=1)).strftime("%Y-%m-%d") + " 10:00\n"
    prompt += "- 'hoje as 15h' = " + hoje_str + " 15:00\n"
    prompt += "- recorrente: true se disser 'todo dia', 'toda semana', 'todo X'\n"
    prompt += "- frequencia: 'diario' ou 'semanal' (null se nao recorrente)\n\n"

    prompt += "=== list_reminders ===\n"
    prompt += "data: {}\n\n"

    prompt += "=== list_tasks ===\n"
    prompt += 'data: {"categoria": null ou "pessoal" ou "profissional"}\n\n'

    prompt += "=== list_expenses ===\n"
    prompt += 'data: {"data_inicio": "YYYY-MM-DD", "data_fim": "YYYY-MM-DD"}\n'
    prompt += "Datas:\n"
    prompt += "- hoje: " + hoje_str + " ate " + hoje_str + "\n"
    prompt += "- ontem: " + ontem_str + " ate " + ontem_str + "\n"
    prompt += "- essa semana: " + segunda_str + " ate " + hoje_str + "\n"
    prompt += "- semana passada: " + seg_passada_str + " ate " + dom_passado_str + "\n"
    prompt += "- esse mes: " + primeiro_mes_str + " ate " + hoje_str + "\n"
    prompt += "- todos: 2000-01-01 ate " + hoje_str + "\n\n"

    prompt += "=== complete_task ===\n"
    prompt += 'data: {"id": numero}\n\n'

    prompt += "=== unknown ===\n"
    prompt += "quando precisar de mais informacao\n"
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