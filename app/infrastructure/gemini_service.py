
import google.generativeai as genai
import base64
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from app.core.config import settings

genai.configure(api_key=settings.API_KEY)

class GeminiService:
    @staticmethod
    def analyze_image(image_path: str, output_path: str = None) -> dict:
        """
        Analisa imagem de PCB e retorna JSON com falhas + imagem marcada
        
        Args:
            image_path: Caminho da imagem original
            output_path: Caminho para salvar imagem anotada (opcional)
            
        Returns:
            dict com 'falhas', 'resumo' e 'imagem_anotada_path'
        """
        model = genai.GenerativeModel("gemini-2.0-flash-exp")

        with open(image_path, "rb") as img_file:
            image_data = img_file.read()

        image_part = {
            "mime_type": "image/jpeg",
            "data": base64.b64encode(image_data).decode('utf-8')
        }

        # Prompt melhorado para coordenadas mais precisas
        prompt = """Analise esta placa eletrônica (PCB) identificando TODAS as falhas visíveis.

                Para CADA falha encontrada, forneça coordenadas PRECISAS do centro da falha.

                Tipos de falhas para detectar:
                - Solda fria (aparência fosca, granulada)
                - Componente faltando
                - Componente deslocado/torto
                - Curto-circuito de solda (ponte entre pads)
                - Excesso de solda
                - Falta de solda
                - Polaridade invertida
                - Componente danificado
                - Trilha danificada

                IMPORTANTE: As coordenadas x,y devem ser percentuais (0-100) baseadas na imagem:
                - x: 0 = borda esquerda, 100 = borda direita
                - y: 0 = topo, 100 = base

                Retorne APENAS JSON válido:
                {
                "falhas": [
                    {
                    "descricao": "descrição detalhada da falha",
                    "tipo": "solda_fria|componente_faltando|curto|deslocado|polaridade|outro",
                    "x": valor entre 0 e 100,
                    "y": valor entre 0 e 100,
                    "severidade": "baixa|média|alta",
                    "componente": "identificação do componente (ex: C1, R5)"
                    }
                ],
                "resumo": "resumo geral",
                "total_falhas": número
                }"""

        result = model.generate_content([image_part, prompt])
        response_text = result.text

        # Remove markdown
        json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
        if json_match:
            response_text = json_match.group(1)

        try:
            analysis = json.loads(response_text)
        except json.JSONDecodeError:
            analysis = {"falhas": [], "resumo": response_text, "total_falhas": 0}

        # Marcar falhas na imagem
        if analysis.get("falhas"):
            annotated_path = GeminiService._mark_defects(
                image_path, 
                analysis["falhas"],
                output_path
            )
            analysis["imagem_anotada_path"] = annotated_path
            analysis["imagem_anotada_gerada"] = True
        else:
            analysis["imagem_anotada_path"] = None
            analysis["imagem_anotada_gerada"] = False

        return analysis

    @staticmethod
    def _mark_defects(image_path: str, falhas: list, output_path: str = None) -> str:
        """
        Marca as falhas detectadas na imagem com círculos, setas e labels
        
        Args:
            image_path: Imagem original
            falhas: Lista de falhas com coordenadas x,y
            output_path: Onde salvar (default: image_path com sufixo _anotada)
            
        Returns:
            Caminho da imagem anotada
        """
        img = Image.open(image_path)
        draw = ImageDraw.Draw(img)
        width, height = img.size

        # Tentar carregar fonte, fallback para default
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
            font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        except:
            font = ImageFont.load_default()
            font_small = font

        # Cores por severidade
        cores = {
            "baixa": "#FFA500",    # Laranja
            "média": "#FF6B00",    # Laranja escuro
            "alta": "#FF0000"      # Vermelho
        }

        for i, falha in enumerate(falhas, 1):
            # Converter coordenadas percentuais para pixels
            x = int((falha["x"] / 100) * width)
            y = int((falha["y"] / 100) * height)
            
            cor = cores.get(falha.get("severidade", "média"), "#FF0000")
            
            # Círculo ao redor da falha
            raio = 30
            draw.ellipse(
                [(x - raio, y - raio), (x + raio, y + raio)],
                outline=cor,
                width=4
            )
            
            # Círculo interno menor
            draw.ellipse(
                [(x - 5, y - 5), (x + 5, y + 5)],
                fill=cor
            )
            
            # Seta apontando para a falha (do canto superior esquerdo)
            arrow_start_x = max(50, x - 80)
            arrow_start_y = max(50, y - 80)
            
            # Linha da seta
            draw.line(
                [(arrow_start_x, arrow_start_y), (x - raio - 5, y - raio - 5)],
                fill=cor,
                width=3
            )
            
            # Ponta da seta (triângulo)
            arrow_size = 10
            angle_x = (x - raio - 5) - arrow_start_x
            angle_y = (y - raio - 5) - arrow_start_y
            length = (angle_x**2 + angle_y**2)**0.5
            
            if length > 0:
                ux, uy = angle_x/length, angle_y/length
                px, py = -uy, ux
                
                tip_x, tip_y = x - raio - 5, y - raio - 5
                base1_x = tip_x - ux*arrow_size + px*arrow_size/2
                base1_y = tip_y - uy*arrow_size + py*arrow_size/2
                base2_x = tip_x - ux*arrow_size - px*arrow_size/2
                base2_y = tip_y - uy*arrow_size - py*arrow_size/2
                
                draw.polygon(
                    [(tip_x, tip_y), (base1_x, base1_y), (base2_x, base2_y)],
                    fill=cor
                )
            
            # Label com número e tipo
            label = f"#{i}"
            componente = falha.get("componente", "")
            if componente:
                label += f" {componente}"
            
            # Background do label
            bbox = draw.textbbox((arrow_start_x, arrow_start_y - 30), label, font=font)
            draw.rectangle(
                [(bbox[0]-5, bbox[1]-2), (bbox[2]+5, bbox[3]+2)],
                fill="black",
                outline=cor,
                width=2
            )
            draw.text(
                (arrow_start_x, arrow_start_y - 30),
                label,
                fill=cor,
                font=font
            )

        # Legenda no rodapé
        # legend_y = height - 100
        # draw.rectangle(
        #     [(10, legend_y), (width - 10, height - 10)],
        #     fill=(0, 0, 0, 200),
        #     outline="white",
        #     width=2
        # )
        
        # draw.text(
        #     (20, legend_y + 10),
        #     f"Total de falhas detectadas: {len(falhas)}",
        #     fill="white",
        #     font=font
        # )
        
        # # Listar falhas
        # y_offset = legend_y + 40
        # for i, falha in enumerate(falhas[:3], 1):  # Mostrar até 3 falhas
        #     texto = f"#{i}: {falha['descricao'][:50]}..."
        #     cor = cores.get(falha.get("severidade", "média"), "#FF0000")
        #     draw.text((20, y_offset), texto, fill=cor, font=font_small)
        #     y_offset += 20

        # Salvar imagem anotada
        if output_path is None:
            path = Path(image_path)
            output_path = str(path.parent / f"{path.stem}_anotada{path.suffix}")
        
        img.save(output_path, quality=95)
        return output_path

    @staticmethod
    def analyze_and_return_image(image_path: str) -> tuple[dict, bytes]:
        """
        Analisa e retorna análise + imagem em bytes para API response
        
        Returns:
            (analysis_dict, image_bytes)
        """
        analysis = GeminiService.analyze_image(image_path)
        
        if analysis.get("imagem_anotada_path"):
            with open(analysis["imagem_anotada_path"], "rb") as f:
                image_bytes = f.read()
        else:
            with open(image_path, "rb") as f:
                image_bytes = f.read()
                
        return analysis, image_bytes