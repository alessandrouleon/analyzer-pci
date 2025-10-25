
from flask import Flask, request, jsonify
import google.generativeai as genai
import base64
import os
import json
import re

app = Flask(__name__)

genai.configure(api_key="AIzaSyCbsPycHGC7J0D7gaBqD7ux_AeZfj-QPbU")

@app.route("/analyze", methods=["POST"])
def analyze_image():
    if "image" not in request.files:
        return jsonify({"error": "Nenhum arquivo 'image' encontrado"}), 400
    
    file = request.files["image"]
    
    if file.filename == "":
        return jsonify({"error": "Nenhum arquivo selecionado"}), 400
    
    image_path = f"./uploads/{file.filename}"
    os.makedirs("./uploads", exist_ok=True)
    file.save(image_path)
    
    try:
        model = genai.GenerativeModel("gemini-2.0-flash")
        
        with open(image_path, "rb") as img_file:
            image_data = img_file.read()
        
        image_part = {
            "mime_type": "image/jpeg",
            "data": base64.b64encode(image_data).decode('utf-8')
        }
        
        # Prompt melhorado para obter coordenadas
        prompt = """Analise esta placa eletrônica e identifique falhas (componentes faltando, deslocados ou falhas de solda).

Para cada falha encontrada, retorne no formato JSON:
{
  "falhas": [
    {
      "descricao": "descrição da falha",
      "x": valor entre 0 e 100 (porcentagem da largura),
      "y": valor entre 0 e 100 (porcentagem da altura),
      "severidade": "baixa|média|alta"
    }
  ],
  "resumo": "resumo geral da análise"
}

Use coordenadas em porcentagem (0-100) para que funcionem em qualquer tamanho de imagem."""

        result = model.generate_content([image_part, prompt])
        
        # Tenta extrair JSON da resposta
        response_text = result.text
        
        # Remove markdown code blocks se existirem
        json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
        if json_match:
            response_text = json_match.group(1)
        
        # Tenta parsear como JSON
        try:
            parsed_result = json.loads(response_text)
            return jsonify(parsed_result)
        except json.JSONDecodeError:
            # Se não for JSON válido, retorna texto bruto
            return jsonify({
                "result": response_text,
                "falhas": []
            })
    
    except Exception as e:
        print(f"Erro detalhado: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5001, debug=True)