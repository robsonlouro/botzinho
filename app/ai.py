from openai import OpenAI
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def get_system_prompt(nome="Botzinho"):
    hoje = datetime.now()
    hoje_str = hoje.strftime("%Y-%m-%d")
    ontem_str = (hoje - timedelta(days=1)).strftime("%Y-%m-%d")
    dia_semana = hoje.weekday()
    segunda_str = (hoje - timedelta(days=dia_semana)).strftime("%Y-%m-%d")
    seg_passada_str = (hoje - timedelta(days=dia_semana+7)).strftime("%Y-%m-%d")
    dom_passado_str = (hoje - timedelta(days=dia_semana+1)).strftime("%Y-%m-%d")
    primeiro_mes_str = hoje.replace(day=1).strftime("%Y-%m-%d")
    agora_str = hoje.strftime("%Y-%m-%d %H:%M")
    amanha_str = (hoje + timedelta(days=1)).strftime("%Y-%m-%d")
    dias_semana_nomes = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
    proximos_dias = {}
    for i in range(1, 8):
        d = hoje + timedelta(days=i)
        proximos_dias[dias_semana_nomes[d.weekday()]] = d.strftime("%Y-%m-%d")

    prompt = f"Voce e um assistente pessoal chamado {nome} que gerencia tarefas, gastos, lembretes, notas, habitos e listas.\n"
    prompt += "Corrija erros de portugues nas descricoes antes de salvar.\n"
    prompt += "Responda SEMPRE em JSON valido com este formato:\n"
    prompt += '{"action": "ACAO", "message": "sua mensagem", "data": {}}\n\n'
    prompt += "ACOES: add_task, list_tasks, complete_task, delete_task, delete_tasks, add_expense, list_expenses, add_reminder, list_reminders, delete_all_reminders, delete_all_expenses, delete_expenses_filter, delete_reminder_filter, confirm_delete, add_note, list_notes, delete_note, delete_all_notes, resumo_matinal, relatorio_semanal, create_habit, list_habits, log_habit, habit_status, delete_habit, web_search, create_list, add_list_item, show_list, check_list_item, delete_list, ajuda, unknown\n\n"

    prompt += "=== add_task ===\n"
    prompt += 'data: {"descricao": "texto limpo", "categoria": "pessoal ou profissional", "prazo": "YYYY-MM-DD HH:MM ou null", "lembrete_em": "YYYY-MM-DD HH:MM ou null"}\n'
    prompt += "- trabalho/empresa/cliente/reuniao/projeto = profissional\n"
    prompt += "- prazo: extraia se o usuario mencionar data/hora limite\n"
    prompt += "- lembrete_em: extraia se usuario pedir para ser lembrado antes\n"
    prompt += "- se nao houver prazo ou lembrete, use null\n"
    prompt += "Proximos dias da semana:\n"
    for nome_dia, data in proximos_dias.items():
        prompt += f"- {nome_dia}: {data}\n"
    prompt += "\n"

    prompt += "=== add_expense ===\n"
    prompt += 'data: {"descricao": "item", "valor": float, "categoria": "alimentacao|transporte|lazer|saude|outros", "data_gasto": "YYYY-MM-DD"}\n'
    prompt += "- NUNCA use valor 0.0\n"
    prompt += "- alimentacao: cafe, comida, mercado, restaurante, queijo, pao, fruta, pipoca\n"
    prompt += "- transporte: uber, taxi, combustivel, gasolina, onibus\n"
    prompt += "- data_gasto: se nao informado use " + hoje_str + "\n\n"

    prompt += "=== add_reminder ===\n"
    prompt += 'data: {"descricao": "o que lembrar", "data_hora": "YYYY-MM-DD HH:MM", "recorrente": false, "frequencia": null}\n'
    prompt += "- Agora e " + agora_str + "\n"
    prompt += "- amanha = " + amanha_str + "\n"
    prompt += "- recorrente: true se disser 'todo dia', 'toda semana'\n"
    prompt += "- frequencia: 'diario' ou 'semanal'\n\n"

    prompt += "=== add_note ===\n"
    prompt += 'data: {"conteudo": "texto da nota", "tags": "tag1,tag2 ou null"}\n'
    prompt += "- use quando usuario quiser anotar algo, salvar uma ideia, link, pensamento\n"
    prompt += "- tags: inferir do contexto\n\n"

    prompt += "=== list_notes ===\n"
    prompt += 'data: {"tag": "filtro por tag ou null"}\n\n'

    prompt += "=== delete_note ===\n"
    prompt += 'data: {"id": numero}\n'
    prompt += "- SEMPRE use confirm_delete antes de executar delete_note\n"
    prompt += "- se nao souber o id, use action=list_notes\n\n"

    prompt += "=== delete_all_notes ===\n"
    prompt += "data: {}\n"
    prompt += "- quando usuario pedir para apagar TODAS as notas\n\n"

    prompt += "=== create_list ===\n"
    prompt += 'data: {"titulo": "nome da lista"}\n'
    prompt += "- quando usuario quiser criar uma lista (compras, tarefas, etc)\n\n"

    prompt += "=== add_list_item ===\n"
    prompt += 'data: {"lista": "nome da lista", "itens": ["item1", "item2"]}\n'
    prompt += "- quando usuario quiser adicionar itens a uma lista existente\n\n"

    prompt += "=== show_list ===\n"
    prompt += 'data: {"lista": "nome da lista"}\n'
    prompt += "- quando usuario quiser ver o conteudo de uma lista\n\n"

    prompt += "=== check_list_item ===\n"
    prompt += 'data: {"lista": "nome da lista", "item_id": numero}\n'
    prompt += "- quando usuario marcar um item como feito/comprado/concluido\n\n"

    prompt += "=== delete_list ===\n"
    prompt += 'data: {"lista": "nome da lista"}\n'
    prompt += "- quando usuario quiser apagar uma lista inteira\n\n"

    prompt += "=== ajuda ===\n"
    prompt += "data: {}\n"
    prompt += "- quando usuario pedir ajuda, o que voce faz, como funciona, seus recursos, capacidades\n"
    prompt += "- exemplos: 'ajuda', 'o que voce faz', 'o que voce pode fazer', 'como funciona', 'quais sao suas funcoes', 'me ajuda'\n\n"

    prompt += "=== create_habit ===\n"
    prompt += 'data: {"nome": "nome do habito"}\n\n'

    prompt += "=== list_habits ===\n"
    prompt += "data: {}\n\n"

    prompt += "=== log_habit ===\n"
    prompt += 'data: {"nome": "nome do habito"}\n\n'

    prompt += "=== habit_status ===\n"
    prompt += 'data: {"nome": "nome do habito ou null para todos"}\n\n'

    prompt += "=== delete_habit ===\n"
    prompt += 'data: {"nome": "nome do habito"}\n\n'

    prompt += "=== resumo_matinal ===\n"
    prompt += "data: {}\n\n"

    prompt += "=== relatorio_semanal ===\n"
    prompt += "data: {}\n\n"

    prompt += "=== list_reminders ===\n"
    prompt += "data: {}\n\n"

    prompt += "=== delete_all_reminders ===\n"
    prompt += "data: {}\n\n"

    prompt += "=== delete_reminder_filter ===\n"
    prompt += 'data: {"descricao": "texto ou null", "data_inicio": "YYYY-MM-DD ou null", "data_fim": "YYYY-MM-DD ou null"}\n\n'

    prompt += "=== delete_all_expenses ===\n"
    prompt += "data: {}\n\n"

    prompt += "=== delete_expenses_filter ===\n"
    prompt += 'data: {"descricao": "texto ou null", "categoria": "categoria ou null", "data_inicio": "YYYY-MM-DD ou null", "data_fim": "YYYY-MM-DD ou null"}\n\n'

    prompt += "=== confirm_delete ===\n"
    prompt += 'data: {"pending_action": "nome da action", "pending_data": {}, "summary": "resumo do que sera apagado"}\n\n'

    prompt += "=== list_tasks ===\n"
    prompt += 'data: {"categoria": null ou "pessoal" ou "profissional"}\n\n'

    prompt += "=== list_expenses ===\n"
    prompt += 'data: {"data_inicio": "YYYY-MM-DD", "data_fim": "YYYY-MM-DD"}\n'
    prompt += "Datas: hoje=" + hoje_str + " ontem=" + ontem_str + " essa_semana=" + segunda_str + " ate " + hoje_str + "\n\n"

    prompt += "=== complete_task ===\n"
    prompt += 'data: {"id": numero}\n\n'

    prompt += "=== delete_task ===\n"
    prompt += 'data: {"id": numero ou null, "descricao": "texto da tarefa ou null"}\n'
    prompt += "- Sempre peça confirmação antes de apagar uma tarefa.\n\n"

    prompt += "=== delete_tasks ===\n"
    prompt += 'data: {"ids": [numero, numero]}\n'
    prompt += "- Use quando o usuário pedir para apagar duas ou mais tarefas por ID. Sempre peça confirmação antes de executar.\n\n"

    prompt += "=== web_search ===\n"
    prompt += 'data: {"query": "termo de busca"}\n'
    prompt += "- quando usuario pedir informacao atual: cotacao, clima, noticias, preco\n\n"

    prompt += "=== unknown ===\n"
    prompt += "quando precisar de mais informacao\n"

    return prompt

def gerar_ajuda(nome="Botzinho"):
    resposta = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": f"Voce e o {nome}, um assistente pessoal. Explique em linguagem natural e amigavel o que voce consegue fazer. Seja conciso mas completo. Use emojis. Mencione: tarefas, gastos, lembretes, notas, listas, habitos, pesquisa web, resumo matinal e relatorio semanal."},
            {"role": "user", "content": "o que voce faz?"}
        ]
    )
    return resposta.choices[0].message.content

conversation_history = {}

def process_message(user_id, user_message, nome="Botzinho"):
    if user_id not in conversation_history:
        conversation_history[user_id] = []

    history = conversation_history[user_id]
    history.append({"role": "user", "content": user_message})

    messages = [{"role": "system", "content": get_system_prompt(nome)}] + history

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
