import json
import re
import requests
import tkinter as tk
from tkinter import filedialog, messagebox

FIREBASE_URL_BASE = "https://vestibula-6e89a-default-rtdb.firebaseio.com/"

def limpar_valor(texto):
    return re.sub(r'[\$\#\[\]\./]', '', texto).strip()

def extrair_quiz_de_txt(caminho_txt):
    with open(caminho_txt, 'r', encoding='utf-8') as f:
        linhas = f.readlines()

    materia = None
    topico = None
    topicos = {}
    perguntas = []
    pergunta_atual = None
    respostas = []

    for linha in linhas:
        linha = linha.strip()

        if linha.startswith("Materia:"):
            materia = limpar_valor(linha.split("Materia:")[1].strip())

        elif linha.startswith("Topico:"):
            if topico and perguntas:
                topicos[topico] = {"perguntas": perguntas}
                perguntas = []
            topico = limpar_valor(linha.split("Topico:")[1].strip())

        elif re.match(r"^\d+\.", linha):
            if pergunta_atual:
                perguntas.append({
                    "pergunta": pergunta_atual,
                    "respostas": respostas
                })
            pergunta_atual = linha[linha.find(".") + 1:].strip()
            respostas = []

        elif re.match(r"^[a-eA-E]\.", linha):
            correta = "resposta correta" in linha.lower()
            texto_resposta = re.sub(r"\s*-\s*resposta correta", "", linha, flags=re.IGNORECASE)[3:].strip()
            respostas.append({
                "texto": texto_resposta,
                "valor": correta
            })

    if pergunta_atual:
        perguntas.append({
            "pergunta": pergunta_atual,
            "respostas": respostas
        })

    if topico:
        topicos[topico] = {"perguntas": perguntas}
    else:
        topicos["Topico_nao_encontrado"] = {"perguntas": perguntas}

    return {
        "quiz": {
            "materia": materia if materia else "Materia_nao_encontrada",
            "topicos": topicos
        }
    }

def enviar_para_firebase(dados):
    try:
        quiz = dados.get("quiz", {})
        materia = quiz.get("materia", "Materia_nao_encontrada")
        topicos = quiz.get("topicos", {})

        for nome_topico, conteudo_topico in topicos.items():
            perguntas = conteudo_topico.get("perguntas", [])


            firebase_url = f"{FIREBASE_URL_BASE}/{materia}/{nome_topico}/perguntas.json"

            response_get = requests.get(firebase_url)
            perguntas_existentes = response_get.json() if response_get.status_code == 200 else {}

            perguntas_texto_existentes = set()
            if perguntas_existentes:
                for pergunta_id, pergunta_data in perguntas_existentes.items():
                    perguntas_texto_existentes.add(pergunta_data.get("pergunta", "").strip().lower())

            for pergunta in perguntas:
                texto_pergunta = pergunta["pergunta"].strip().lower()
                if texto_pergunta in perguntas_texto_existentes:
                    print(f"Pergunta já existe em {materia}/{nome_topico}: {pergunta['pergunta']}")
                    continue  # Pula essa pergunta

                response_post = requests.post(firebase_url, json=pergunta)
                if response_post.status_code == 200:
                    print(f"Pergunta adicionada em {materia}/{nome_topico}")
                else:
                    print(f"Erro ao adicionar pergunta em {materia}/{nome_topico}: {response_post.status_code}")
                    print(response_post.text)
                    return

    except Exception as e:
        messagebox.showerror("Erro", f"Ocorreu um erro: {str(e)}")

def selecionar_arquivo_txt():
    caminho_txt = filedialog.askopenfilename(
        title="Selecione o arquivo .txt com perguntas",
        filetypes=[("Arquivos de Texto", "*.txt")]
    )
    if not caminho_txt:
        return

    try:
        dados = extrair_quiz_de_txt(caminho_txt)
        enviar_para_firebase(dados)
        messagebox.showinfo("Sucesso", "Perguntas enviadas com sucesso ao Banco de Dados!")
    except Exception as e:
        messagebox.showerror("Erro", f"Ocorreu um erro: {str(e)}")

# Interface Tkinter
root = tk.Tk()
root.title("Enviar perguntas - App Vestibula")
root.geometry("400x150")
root.resizable(False, False)

label = tk.Label(root, text="Clique para selecionar o documento .txt:")
label.pack(pady=20)

botao = tk.Button(root, text="Selecionar Arquivo .txt", command=selecionar_arquivo_txt)
botao.pack(pady=10)

root.mainloop()
