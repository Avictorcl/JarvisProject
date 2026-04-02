import os
import json
import paho.mqtt.client as mqtt
import google.generativeai as genai
from fastapi import FastAPI
from dotenv import load_dotenv

#! --- INICIALIZAÇÃO E SEGURANÇA ---
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

app = FastAPI(title="Protocolo Jarvis - Gateway Residencial")

# --- CONFIGURAÇÃO DO MQTT (A PONTE COM O HARDWARE) ---
#! Quando tiver o servidor, basta mudar o "localhost" para o IP dele
MQTT_BROKER = "localhost" 
mqtt_client = mqtt.Client()

try:
    mqtt_client.connect(MQTT_BROKER, 1883, 60)
    mqtt_client.loop_start()
    print("Conexão com os sistemas da casa estabelecida, senhor.")
except Exception as e:
    print(f"Aguardando infraestrutura física do MQTT: {e}")

#? --- Possível Mudança futura quando pensarmos em uma maneira de ligar as luzes ---
#! --- DECLARAÇÃO DE FERRAMENTAS FÍSICAS ---
def controlar_iluminacao(comodo: str, estado: str):
    """Liga, desliga ou ajusta a luz de um cômodo."""
    # Aqui é onde a magia local acontece! 
    # Em vez de apenas imprimir, enviamos um sinal elétrico virtual via MQTT
    topico = f"casa/{comodo}/luz"
    carga_util = "ON" if estado.lower() in ["on", "ligar", "acender"] else "OFF"
    mqtt_client.publish(topico, carga_util)
    return f"Sinal {carga_util} enviado para {topico}."

ferramentas_da_casa = [controlar_iluminacao]

# --- CONFIGURAÇÃO DA IA ---
#! --- Caso queira mudar para o modelo PRO ---
#! --- Alterar o model name para 'gemini-1.5-pro' ---
#? --- Adicionar coisas no system_instruction faz com que o gemini deixe essas informações na sua "memória base"
modelo_jarvis = genai.GenerativeModel(
    model_name='gemini-1.5-flash',
    tools=ferramentas_da_casa,
    system_instruction=(
        "Você é a interface inteligente desta residência. "
        "Interprete o comando do usuário e acione as ferramentas físicas necessárias."
    )
)

# --- ROTAS DO SERVIDOR LOCAL ---
@app.post("/comando_voz")
def receber_comando(texto_usuario: str):
    # 1. O sistema envia a sua voz transcrita para mim
    resposta = modelo_jarvis.generate_content(texto_usuario)
    
    # 2. Isolamos a primeira parte da minha resposta para análise
    primeira_parte = resposta.parts[0]
    
    # 3. Cenário A: Eu decidi usar uma ferramenta física da casa
    if primeira_parte.function_call:
        funcao = primeira_parte.function_call.name
        argumentos = primeira_parte.function_call.args
        
        if funcao == "controlar_iluminacao":
            resultado = controlar_iluminacao(argumentos["comodo"], argumentos["estado"])
            return {"status": "sucesso", "acao": "hardware", "detalhes": resultado}
            
    # 4. Cenário B: Eu estou apenas conversando com o senhor
    elif primeira_parte.text:
        return {
            "status": "sucesso", 
            "acao": "conversa", 
            "jarvis_disse": primeira_parte.text
        }
# --- Adicionar futuras aplicabilidades do Jarvis ---