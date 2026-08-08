from ddgs import DDGS
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def pesquisar_web(query: str) -> str:
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(query, max_results=3))
        if not resultados:
            return "Não encontrei resultados para essa busca."

        contexto = "\n\n".join([f"{r['title']}: {r['body']}" for r in resultados])

        resposta = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Voce e um assistente que resume resultados de busca de forma curta e direta em portugues. Responda em no maximo 3 linhas com o que o usuario precisa saber."},
                {"role": "user", "content": f"Pergunta: {query}\n\nResultados:\n{contexto}"}
            ]
        )
        return resposta.choices[0].message.content

    except Exception as e:
        return f"Erro na busca: {e}"